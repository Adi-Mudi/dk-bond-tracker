/// The whole app as main.dart puts it together, with a server in place of the
/// engine. Every connection of the app is noted (FEAT-118 XC-9, ADR-0073).
/// The engine of main.dart lives as long as the test file: one test per file.
library;

import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/main.dart' as app;
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

import 'identity_help.dart';

/// Notes the port of each connection, and lets it through.
class _Noted extends HttpOverrides {
  final ports = <int>[];

  @override
  HttpClient createHttpClient(SecurityContext? context) =>
      super.createHttpClient(context)
        ..connectionFactory = (url, _, _) {
          ports.add(url.port);
          return SecureSocket.startConnect(
            url.host,
            url.port,
            context: context,
          );
        };
}

class WholeApp {
  WholeApp(this.tester);

  final WidgetTester tester;
  final folder = Directory.systemTemp.createTempSync('feat118-main-');
  final _noted = _Noted();
  HttpServer? _server;

  /// How often the app started an engine, and how often it made a certificate.
  int starts = 0;
  int locks = 0;
  int _made = 0;

  List<int> get asked => _noted.ports;
  int get port => _server!.port;

  File _run(String name) => File('${folder.path}/run/$name');

  /// As the engine does it: the key first, the port last.
  void tell({bool withPort = true}) {
    _run('nonce').writeAsStringSync('key $starts');
    if (withPort) _run('port').writeAsStringSync('$port');
  }

  void stops() => _run('running').deleteSync();

  Future<void> until(bool Function() there) async {
    final clock = Stopwatch()..start();
    while (!there() && clock.elapsed.inSeconds < 20) {
      await Future<void>.delayed(const Duration(milliseconds: 20));
    }
  }

  /// A question of a page. Good or bad, only the port counts here.
  Future<void> ask() async {
    final scope = tester.element(find.byType(app.DkBondAlertApp));
    final EngineApi api = StateScope.containerOf(scope).read(apiProvider);
    try {
      await api.getSyncState();
    } on Object {
      return;
    }
  }

  Future<String> _newCertificate() async {
    locks++;
    final own = await newIdentity();
    await _server?.close(force: true);
    final server = _server = await HttpServer.bindSecure(
      '127.0.0.1',
      0,
      SecurityContext(withTrustedRoots: false)
        ..useCertificateChainBytes(own.both.codeUnits)
        ..usePrivateKeyBytes(own.both.codeUnits),
    );
    server.listen((request) {
      request.response.write('{"status":"ok","version":"1.0.0"}');
      request.response.close().ignore();
    });
    _made++;
    return own.certificate;
  }

  /// Runs [steps] in real time. Look at what they gave only afterwards: until
  /// then the app, not the test tool, gets every mistake.
  Future<void> run(
    void Function() engine,
    Future<void> Function() steps,
  ) async {
    final before = (
      HttpOverrides.current,
      FlutterError.onError,
      PlatformDispatcher.instance.onError,
      app.runEngine,
    );
    HttpOverrides.global = _noted;
    _run('x').parent.createSync();
    tester.binding.defaultBinaryMessenger
      ..setMockMethodCallHandler(
        const MethodChannel('plugins.flutter.io/path_provider'),
        (_) async => folder.path,
      )
      ..setMockMethodCallHandler(const MethodChannel('dkbt/phone'), (
        call,
      ) async {
        if (call.method != 'identity') return null;
        final folder = (call.arguments as Map)['folder'] as String;
        final made = await _newCertificate();
        await emptyIdentity(Directory(folder));
        return made;
      });
    app.runEngine = (_) async {
      final mine = ++starts;
      await until(() => _made >= mine); // the engine waits for its certificate
      engine();
    };
    await tester.runAsync(() async {
      app.main(const []);
      await tester.pump();
      await steps();
      await _server?.close(force: true);
    });
    await tester.pumpWidget(const SizedBox());
    HttpOverrides.global = before.$1;
    FlutterError.onError = before.$2;
    PlatformDispatcher.instance.onError = before.$3;
    app.runEngine = before.$4;
    folder.deleteSync(recursive: true);
  }
}
