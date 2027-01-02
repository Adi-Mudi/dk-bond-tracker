import 'dart:convert';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/web_client.dart';
import 'package:flutter_test/flutter_test.dart';

import 'identity_help.dart';

/// The app trusts exactly one certificate, for 127.0.0.1, and nothing else.
Future<HttpServer> serve(Identity own) async {
  final context = SecurityContext(withTrustedRoots: false)
    ..useCertificateChainBytes(own.both.codeUnits)
    ..usePrivateKeyBytes(own.both.codeUnits)
    ..minimumTlsProtocolVersion = TlsProtocolVersion.tls1_3;
  final server = await HttpServer.bindSecure('127.0.0.1', 0, context);
  addTearDown(() => server.close(force: true));
  server.listen((request) {
    request.response.write('ok');
    request.response.close().ignore();
  }, onError: (_) {});
  return server;
}

EngineLine trusting(Identity known) {
  final line = EngineLine()..trust(known.certificate.codeUnits);
  addTearDown(line.close);
  return line;
}

Future<String> ask(Uri address, {required Identity known}) =>
    trusting(known).read(address);

Uri at(int port, {String scheme = 'https', String host = '127.0.0.1'}) =>
    Uri(scheme: scheme, host: host, port: port, path: '/health');

void main() {
  // The app takes it like an engine that is not there: it asks again or tells the owner.
  final refused = throwsA(isA<ClientException>());

  setUp(() {
    // The test tool gives every client a false answer; here the real one is asked.
    final before = HttpOverrides.current;
    HttpOverrides.global = null;
    addTearDown(() => HttpOverrides.global = before);
  });

  test(
    'FEAT118 XC6 TC25 exactly the certificate of this start is accepted',
    () async {
      final own = await newIdentity();
      final server = await serve(own);
      expect(await ask(at(server.port), known: own), 'ok');
    },
  );

  test(
    'FEAT118 XC6 TC26 before the first start of the engine nobody is asked',
    () async {
      final server = await serve(await newIdentity());
      await expectLater(EngineLine().get(at(server.port)), refused);
    },
  );

  test(
    'FEAT118 XC6 TC26 a foreign certificate for the same address is refused',
    () async {
      final own = await newIdentity();
      final server = await serve(await newIdentity());
      await expectLater(ask(at(server.port), known: own), refused);
    },
  );

  test(
    'FEAT118 XC6 TC26 the certificate of the start before is refused',
    () async {
      final before = await newIdentity();
      final now = await newIdentity();
      final server = await serve(now);
      await expectLater(ask(at(server.port), known: before), refused);
      expect(await ask(at(server.port), known: now), 'ok');
    },
  );

  test(
    'FEAT118 XC6 TC26 our certificate for another address is refused',
    () async {
      for (final other in ['IP:127.0.0.2', 'DNS:localhost', 'DNS:127.0.0.1']) {
        final own = await newIdentity(other);
        final server = await serve(own);
        await expectLater(
          ask(at(server.port), known: own),
          refused,
          reason: other,
        );
      }
    },
  );

  test('FEAT118 XC6 TC26 the list of the phone alone does not trust our certificate', () async {
    final own = await newIdentity();
    final server = await serve(own);
    final client = HttpClient(context: SecurityContext(withTrustedRoots: true));
    addTearDown(() => client.close(force: true));
    await expectLater(
      client.getUrl(at(server.port)),
      throwsA(isA<HandshakeException>()),
    );
  });

  test('FEAT118 XC6 TC26 a certificate that the list of the phone trusts is '
      'still refused', () async {
    final onTheList = await newIdentity();
    final own = await newIdentity();
    final server = await serve(onTheList);
    final folder = Directory.systemTemp.createTempSync('list');
    addTearDown(() => folder.deleteSync(recursive: true));
    final list = File('${folder.path}/list')
      ..writeAsStringSync(onTheList.certificate);
    final known = File('${folder.path}/own')
      ..writeAsStringSync(own.certificate);
    final ran = await Process.run('dart', [
      '--root-certs-file=${list.path}',
      '--packages=.dart_tool/package_config.json',
      'test/core/network/trusts_only_one.dart',
      '${server.port}',
      known.path,
    ]);
    expect(
      ran.stdout,
      'the list: 200\nthe app: refused\n',
      reason: '${ran.stderr}',
    );
  });

  test('FEAT118 XC6 TC26 an engine without a lock gets no question', () async {
    final own = await newIdentity();
    var asked = 0;
    final plain = await HttpServer.bind('127.0.0.1', 0);
    addTearDown(() => plain.close(force: true));
    plain.listen((_) => asked++, onError: (_) {});
    await expectLater(ask(at(plain.port), known: own), refused);
    expect(asked, 0);
  });

  test('FEAT118 XC6 TC26 a question without a lock gets no answer', () async {
    final own = await newIdentity();
    final server = await serve(own);
    await expectLater(
      ask(at(server.port, scheme: 'http'), known: own),
      refused,
    );
  });

  test('FEAT118 XC6 TC26 the app offers no older lock than TLS 1.3', () async {
    final own = await newIdentity();
    Future<List<int>> versions({required bool ours}) async {
      final listener = await ServerSocket.bind('127.0.0.1', 0);
      addTearDown(listener.close);
      final hello = listener.first.then((line) async {
        final first = await line.first;
        line.destroy();
        return first;
      });
      final address = at(listener.port);
      await expectLater(
        ours
            ? ask(address, known: own)
            : HttpClient(context: SecurityContext(withTrustedRoots: false))
                  .getUrl(address),
        throwsA(isA<Exception>()),
      );
      return offered(await hello);
    }

    expect(await versions(ours: true), [0x0304]);
    // Without our setting TLS 1.2 is offered too, so the test sees the difference.
    expect(await versions(ours: false), contains(0x0303));
  });

  group('FEAT118 XC7 a packed answer of the engine', () {
    final packed = gzip.encode(utf8.encode(jsonEncode(_state)));
    late List<HttpRequest> asked;
    late List<int> sent;
    late EngineApi api;

    setUp(() async {
      asked = [];
      final own = await newIdentity();
      final server = await HttpServer.bindSecure(
        '127.0.0.1',
        0,
        SecurityContext(withTrustedRoots: false)
          ..useCertificateChainBytes(own.both.codeUnits)
          ..usePrivateKeyBytes(own.both.codeUnits),
      );
      addTearDown(() => server.close(force: true));
      server.listen((request) async {
        asked.add(request);
        final line = await request.response.detachSocket(writeHeaders: false);
        line
          ..write(
            'HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\n'
            'Content-Length: ${packed.length}\r\n\r\n',
          )
          ..add(sent);
        await line.flush();
        await line.close();
      }, onError: (_) {});
      api = EngineApi(
        ApiClient(
          client: trusting(own),
          door: () => (port: server.port, nonce: 'key'),
          pause: (_) async {},
        ),
      );
    });

    test('TC32 the app asks for it and reads it', () async {
      sent = packed;
      expect((await api.getSyncState()).value.state, SyncState.synced);
      expect(asked.single.headers.value('Accept-Encoding'), 'gzip');
    });

    for (final kept in [0, 9, packed.length ~/ 2, packed.length - 1]) {
      test('TC33 cut after $kept bytes it is refused', () async {
        sent = packed.sublist(0, kept);
        await expectLater(api.getSyncState(), throwsA(isA<ApiFailure>()));
        expect(asked.length, 3, reason: 'asked again, like no answer');
      });
    }

    for (final (part, at) in [
      ('head', 0),
      ('body', packed.length ~/ 2),
      ('sum', packed.length - 6),
    ]) {
      test('TC34 damaged in its $part it is refused', () async {
        sent = [...packed]..[at] ^= 0xff;
        await expectLater(api.getSyncState(), throwsA(isA<ApiFailure>()));
      });
    }
  });

  group('FEAT118 XC8 the line of the app itself', () {
    late Identity own;
    late HttpServer server;
    late EngineLine line;
    late Set<int> doors; // one for every line that was opened
    late List<HttpRequest> asked;
    Future<void> Function(HttpRequest)? cut;

    Future<HttpServer> engine(Identity own, [int port = 0]) async {
      final opened = await HttpServer.bindSecure(
        '127.0.0.1',
        port,
        SecurityContext(withTrustedRoots: false)
          ..useCertificateChainBytes(own.both.codeUnits)
          ..usePrivateKeyBytes(own.both.codeUnits),
      );
      opened.listen((request) async {
        doors.add(request.connectionInfo!.remotePort);
        asked.add(request);
        if (cut != null) return cut!(request);
        await request.drain<void>();
        request.response.write(
          request.uri.path == '/health' ? '{}' : jsonEncode(_state),
        );
        await request.response.close();
      }, onError: (_) {});
      return opened;
    }

    EngineApi api() => EngineApi(
      ApiClient(
        client: line,
        door: () => (port: server.port, nonce: 'key'),
        pause: (_) async {},
      ),
    );

    setUp(() async {
      doors = {};
      asked = [];
      cut = null;
      own = await newIdentity();
      server = await engine(own);
      line = trusting(own);
    });
    tearDown(() => server.close(force: true));

    test('TC36 questions that only read share one line', () async {
      for (var turn = 0; turn < 5; turn++) {
        await api().getSyncState();
      }
      expect((asked.length, doors.length), (5, 1));
    });

    test('TC37 a Fetch and a Save never use a line that was kept', () async {
      await api().getSyncState();
      await api().triggerSync();
      await api().triggerSync();
      expect((asked.length, doors.length), (3, 3));
      await api().getSyncState();
      expect(doors.length, 3, reason: 'the kept line is still good');
    });

    test('TC38 a new start of the engine: Fetch and page at once', () async {
      await api().getSyncState();
      final port = server.port;
      await server.close(force: true);
      own = await newIdentity();
      server = await engine(own, port);
      line.trust(own.certificate.codeUnits);
      await api().triggerSync();
      await api().getSyncState();
      expect(asked.length, 3, reason: 'nothing was asked twice');
    });

    test('TC39 a kept line that died is asked again by itself', () async {
      await api().getSyncState();
      cut = (request) async {
        cut = null;
        (await request.response.detachSocket(writeHeaders: false)).destroy();
      };
      await api().getSyncState();
      expect(asked.length, 3);
    });

    test(
      'TC40 a Save cut in the middle has one key, a Fetch no repeat',
      () async {
        await api().getSyncState();
        Future<void> once(HttpRequest request) async {
          cut = null;
          await request.drain<void>();
          (await request.response.detachSocket(writeHeaders: false)).destroy();
        }

        cut = once;
        await api().dismissAlert(alertId: 'a');
        final saves = asked.skip(1).toList();
        expect(saves.length, 2);
        expect(
          saves.map((r) => r.headers.value('Idempotency-Key')).toSet().length,
          1,
          reason: 'the engine then does the work only once',
        );
        cut = once;
        await expectLater(api().triggerSync(), throwsA(isA<ApiFailure>()));
        expect(asked.length, 4);
      },
    );
  });
}

/// The versions in the first message of a client (RFC 8446, 4.2.1: extension 43).
List<int> offered(List<int> hello) {
  int two(int at) => hello[at] << 8 | hello[at + 1];
  var at = 5 + 4 + 2 + 32; // record, message, old version, random
  at += 1 + hello[at]; // session
  at += 2 + two(at); // ciphers
  at += 1 + hello[at]; // compression
  final end = at + 2 + two(at);
  at += 2;
  while (at < end) {
    if (two(at) == 43) {
      final count = hello[at + 4] ~/ 2;
      return [for (var i = 0; i < count; i++) two(at + 5 + 2 * i)];
    }
    at += 4 + two(at + 2);
  }
  return const [];
}

const _state = {
  'state': 'synced',
  'success': true,
  'lastFetched': null,
  'stale': false,
  'error': null,
  'done': 0,
  'total': 0,
  'failed': 0,
  'failure': null,
  'waitSeconds': 0,
  'nseReading': false,
  'nseSilent': false,
  'latestTradingDay': null,
};
