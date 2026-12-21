import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:local_auth/local_auth.dart';
import 'package:path_provider/path_provider.dart';
import 'package:serious_python/bridge.dart';
import 'package:serious_python/serious_python.dart';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/storage/secret_store.dart';
import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/l10n/app_localizations.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  LicenseRegistry.addLicense(fontLicences);
  runApp(
    ProviderScope(
      overrides: [
        apiProvider.overrideWithValue(
          EngineApi(ApiClient(nonce: () => _engine!.nonce)),
        ),
      ],
      child: DkBondAlertApp(startEngine: startEngine, unlock: unlock),
    ),
  );
}

/// The fonts are files, not packages, so their licences are added by hand.
Stream<LicenseEntry> fontLicences() async* {
  for (final font in ['Inter', 'JetBrainsMono']) {
    final text = await rootBundle.loadString('assets/fonts/$font-OFL.txt');
    yield LicenseEntryWithLineBreaks([font], text);
  }
}

Engine? _engine;

/// The way of the engine to the safe storage; it lives as long as the engine.
final PythonBridge _secrets = PythonBridge()
  ..messages.listen((question) async {
    _secrets.send(await const SecretStore().answer(question));
  });

Future<String> startEngine() async {
  final clock = Stopwatch()..start();
  // One engine for the life of the app: "Try again" must know the first start.
  final engine = _engine ??= Engine(
    dataDir: await getApplicationSupportDirectory(),
    run: (environment) async {
      final problem = await SeriousPython.run(
        environmentVariables: {
          ...environment,
          'DKBT_SECRETS_PORT': '${_secrets.port}',
        },
      );
      if (problem != null) throw StateError(problem);
    },
  );
  final version = await engine.start(release: kReleaseMode);
  debugPrint('engine ready in ${clock.elapsedMilliseconds} ms');
  return version;
}

/// Asks for the fingerprint, face or screen lock of the phone (SEC-02).
/// A phone without a screen lock never opens the app: a tap leads to Android's page to set one.
Future<bool> unlock(String reason, {required bool tapped}) async {
  try {
    return await LocalAuthentication().authenticate(
      localizedReason: reason,
      sensitiveTransaction: false,
    );
  } on LocalAuthException catch (e) {
    if (tapped && e.code == LocalAuthExceptionCode.noCredentialsSet) {
      await const MethodChannel('dkbt/phone').invokeMethod('setScreenLock');
    }
    return false;
  }
}

class DkBondAlertApp extends StatefulWidget {
  const DkBondAlertApp({
    required this.startEngine,
    required this.unlock,
    super.key,
  });

  final Future<String> Function() startEngine;
  final Unlock unlock;

  @override
  State<DkBondAlertApp> createState() => _DkBondAlertAppState();
}

class _DkBondAlertAppState extends State<DkBondAlertApp> {
  late Future<String> _start = widget.startEngine();

  late final GoRouter _router = createRouter({
    // Empty until each feature brings its page (steps 7 to 18).
    for (final path in [...AppRoute.menu, ...AppRoute.more])
      path: (context) => const SizedBox.expand(),
  });

  @override
  void dispose() {
    _router.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp.router(
    onGenerateTitle: (context) => AppLocalizations.of(context).appName,
    debugShowCheckedModeBanner: false,
    theme: appTheme,
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    routerConfig: _router,
    builder: (context, pages) => FutureBuilder<String>(
      future: _start,
      builder: (context, state) {
        if (state.connectionState != ConnectionState.done) {
          return const StartPage();
        }
        if (state.hasError) {
          return FaultPage(
            onRetry: () => setState(() {
              _start = widget.startEngine();
            }),
          );
        }
        return AppLock(unlock: widget.unlock, child: pages!);
      },
    ),
  );
}
