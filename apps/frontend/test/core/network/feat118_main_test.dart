// The app as main.dart puts it together asks no port that its engine has not
// told (FEAT-118 XC-9, ADR-0073). Every connection of the app is noted here.
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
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

void main() {
  testWidgets('FEAT118 XC9 TC55 the app asks only the port that its engine '
      'told, and nobody while there is none', (tester) async {
    final folder = Directory.systemTemp.createTempSync('feat118-main-');
    final noted = _Noted();
    final before = (
      HttpOverrides.current,
      FlutterError.onError,
      PlatformDispatcher.instance.onError,
      app.runEngine,
    );
    HttpOverrides.global = noted;
    final messages = tester.binding.defaultBinaryMessenger;
    HttpServer? server;
    messages
      ..setMockMethodCallHandler(
        const MethodChannel('plugins.flutter.io/path_provider'),
        (_) async => folder.path,
      )
      ..setMockMethodCallHandler(const MethodChannel('dkbt/phone'), (
        call,
      ) async {
        if (call.method != 'identity') return null;
        // As the phone: a new certificate, and its port opens with it.
        final own = await newIdentity();
        await server?.close(force: true);
        server = await HttpServer.bindSecure(
          '127.0.0.1',
          0,
          SecurityContext(withTrustedRoots: false)
            ..useCertificateChainBytes(own.both.codeUnits)
            ..usePrivateKeyBytes(own.both.codeUnits),
        );
        server!.listen((request) {
          request.response.write('{"status":"ok","version":"1.0.0"}');
          request.response.close().ignore();
        });
        return own.certificate;
      });
    final run = Directory('${folder.path}/run')..createSync();
    var starts = 0;
    app.runEngine = (_) async {
      File('${run.path}/nonce').writeAsStringSync('key ${++starts}');
      if (starts > 1) return; // it tells no port
      File('${run.path}/port').writeAsStringSync('${server!.port}');
    };

    // Looked at only at the end, when the test tool has its own handlers back.
    late int first;
    late List<int> told, untold;
    Object? end;
    await tester.runAsync(() async {
      app.main(const []);
      await tester.pump();
      Future<void> until(bool Function() there) async {
        final clock = Stopwatch()..start();
        while (!there() && clock.elapsed.inSeconds < 20) {
          await Future<void>.delayed(const Duration(milliseconds: 20));
        }
      }

      await until(() => noted.ports.isNotEmpty);
      final api = StateScope.containerOf(
        tester.element(find.byType(app.DkBondAlertApp)),
      ).read(apiProvider);
      Future<void> ask() async {
        try {
          await api.getSyncState();
        } on Object {
          // Good or bad, only the port counts here.
        }
      }

      await ask();
      first = server!.port;
      told = [...noted.ports];

      // A new start whose engine tells no port: nobody is asked any more.
      noted.ports.clear();
      File('${run.path}/stopped').createSync();
      final again = app.startEngine().then<Object?>(
        (version) => version,
        onError: (Object e) => e,
      );
      await until(() => starts == 2);
      await ask();
      File('${run.path}/stopped').createSync();
      end = await again;
      untold = [...noted.ports];
      await server!.close(force: true);
    });

    await tester.pumpWidget(const StateScope(child: SizedBox()));
    HttpOverrides.global = before.$1;
    FlutterError.onError = before.$2;
    PlatformDispatcher.instance.onError = before.$3;
    app.runEngine = before.$4;
    folder.deleteSync(recursive: true);
    expect(told.toSet(), {first});
    expect(untold, isEmpty);
    expect(starts, 2);
    expect(end, isA<EngineNotReady>());
  });
}
