import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// The proof of issue 564, before any code of the app: Dart accepts exactly one certificate for
/// 127.0.0.1 and refuses everything else. The keys are made here, stay in the memory of this test
/// and are used once; no file ever holds one.
typedef Identity = ({List<int> certificate, List<int> secret});

/// A new key pair (EC P-256) with a certificate signed by itself, valid for [address] only.
Future<Identity> newIdentity([String address = 'IP:127.0.0.1']) async {
  final made = await Process.run('openssl', [
    ...['req', '-x509', '-newkey', 'ec', '-noenc', '-days', '1'],
    ...['-pkeyopt', 'ec_paramgen_curve:P-256', '-subj', '/CN=engine'],
    ...['-addext', 'subjectAltName=$address'],
    ...['-keyout', '-', '-out', '-'],
  ]);
  expect(made.exitCode, 0, reason: '${made.stderr}');
  List<int> part(String name) => utf8.encode(
    RegExp(
      '-----BEGIN $name-----.*?-----END $name-----\n',
      dotAll: true,
    ).stringMatch(made.stdout as String)!,
  );
  return (certificate: part('CERTIFICATE'), secret: part('PRIVATE KEY'));
}

Future<HttpServer> serve(Identity own) async {
  final context = SecurityContext(withTrustedRoots: false)
    ..useCertificateChainBytes(own.certificate)
    ..usePrivateKeyBytes(own.secret)
    ..minimumTlsProtocolVersion = TlsProtocolVersion.tls1_3;
  final server = await HttpServer.bindSecure('127.0.0.1', 0, context);
  addTearDown(() => server.close(force: true));
  server.listen((request) {
    request.response.write('ok');
    request.response.close().ignore();
  }, onError: (_) {});
  return server;
}

/// Asks as the app would: it trusts [known] and nothing else, not the list of the phone.
Future<String> ask(
  Uri address, {
  required Identity known,
  SecurityContext? context,
}) async {
  final client = HttpClient(
    context:
        context ??
        (SecurityContext(withTrustedRoots: false)
          ..setTrustedCertificatesBytes(known.certificate)
          ..minimumTlsProtocolVersion = TlsProtocolVersion.tls1_3),
  );
  addTearDown(() => client.close(force: true));
  final answer = await (await client.getUrl(address)).close();
  return utf8.decodeStream(answer);
}

Uri at(int port, {String scheme = 'https', String host = '127.0.0.1'}) =>
    Uri(scheme: scheme, host: host, port: port, path: '/health');

void main() {
  final refused = throwsA(isA<HandshakeException>());

  setUp(() {
    // The test tool gives every client a false answer; here the real one is asked.
    final before = HttpOverrides.current;
    HttpOverrides.global = null;
    addTearDown(() => HttpOverrides.global = before);
  });

  test('exactly the certificate of this start is accepted', () async {
    final own = await newIdentity();
    final server = await serve(own);
    expect(await ask(at(server.port), known: own), 'ok');
  });

  test('a foreign certificate for the same address is refused', () async {
    final own = await newIdentity();
    final server = await serve(await newIdentity());
    await expectLater(ask(at(server.port), known: own), refused);
  });

  test('the certificate of the start before is refused', () async {
    final before = await newIdentity();
    final now = await newIdentity();
    final server = await serve(now);
    await expectLater(ask(at(server.port), known: before), refused);
    expect(await ask(at(server.port), known: now), 'ok');
  });

  test('our certificate for another address is refused', () async {
    for (final other in ['IP:127.0.0.2', 'DNS:localhost', 'DNS:127.0.0.1']) {
      final own = await newIdentity(other);
      final server = await serve(own);
      await expectLater(
        ask(at(server.port), known: own),
        refused,
        reason: other,
      );
    }
  });

  test('the list of the phone alone does not trust our certificate', () async {
    final own = await newIdentity();
    final server = await serve(own);
    await expectLater(
      ask(
        at(server.port),
        known: own,
        context: SecurityContext(withTrustedRoots: true),
      ),
      refused,
    );
  });

  test('an engine without a lock gets no question', () async {
    final own = await newIdentity();
    var asked = 0;
    final plain = await HttpServer.bind('127.0.0.1', 0);
    addTearDown(() => plain.close(force: true));
    plain.listen((_) => asked++, onError: (_) {});
    await expectLater(ask(at(plain.port), known: own), refused);
    expect(asked, 0);
  });

  test('a question without a lock gets no answer', () async {
    final own = await newIdentity();
    final server = await serve(own);
    await expectLater(
      ask(at(server.port, scheme: 'http'), known: own),
      throwsA(isA<IOException>()),
    );
  });

  test('the app offers no older lock than TLS 1.3', () async {
    final own = await newIdentity();
    Future<List<int>> versions({required bool only13}) async {
      final listener = await ServerSocket.bind('127.0.0.1', 0);
      addTearDown(listener.close);
      final hello = listener.first.then((line) async {
        final first = await line.first;
        line.destroy();
        return first;
      });
      final context = SecurityContext(withTrustedRoots: false)
        ..setTrustedCertificatesBytes(own.certificate);
      if (only13) {
        context.minimumTlsProtocolVersion = TlsProtocolVersion.tls1_3;
      }
      await expectLater(
        ask(at(listener.port), known: own, context: context),
        throwsA(isA<IOException>()),
      );
      return offered(await hello);
    }

    expect(await versions(only13: true), [0x0304]);
    // Without our setting TLS 1.2 is offered too, so the test sees the difference.
    expect(await versions(only13: false), contains(0x0303));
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
