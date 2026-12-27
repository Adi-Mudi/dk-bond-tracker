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
import 'package:app/core/router/app_router.dart';
import 'package:app/core/storage/secret_store.dart';
import 'package:app/core/storage/shell_log.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/core/widgets/focus_ring.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/features/watchlist/presentation/pages/watchlist_page.dart';
import 'package:app/features/watchlist/presentation/state/sync.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/l10n/app_localizations.dart';

final ShellLog _log = ShellLog();

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  _log.catchErrors();
  WidgetsBinding.instance.addPostFrameCallback((_) => logStart(_log));
  LicenseRegistry.addLicense(fontLicences);
  runApp(
    ProviderScope(
      overrides: [
        apiProvider.overrideWithValue(
          EngineApi(
            ApiClient(
              nonce: () => _engine!.nonce,
              ready: () async => _started,
              onFailure: (operation, status, failure, time) =>
                  _log.event('WARNING', 'api_call_failed', {
                    'operationId': operation,
                    'status': status,
                    'code': failure.problem?.code.wire,
                    'correlationId': failure.problem?.correlationId,
                    'durationMs': time.inMilliseconds,
                  }),
            ),
          ),
        ),
      ],
      child: DkBondAlertApp(
        startEngine: () => _started = startEngine(),
        unlock: unlock,
      ),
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

/// The first lines of a start: how fast, which phone, and how the last run ended.
Future<void> logStart(ShellLog log) async {
  Map<String, Object?>? phone;
  try {
    phone = await const MethodChannel('dkbt/phone').invokeMapMethod('start');
  } on Exception {
    return;
  }
  if (phone == null) return;
  final exit = phone.remove('exit') as Map<Object?, Object?>?;
  log.event('INFO', 'shell_started', {
    ...phone,
    'buildType': kReleaseMode ? 'release' : 'debug',
  });
  if (exit == null) return;
  log.event('WARNING', 'previous_exit', {
    'exitReason': exit['reason'],
    'exitTime': DateTime.fromMillisecondsSinceEpoch(
      exit['time']! as int,
      isUtc: true,
    ).toIso8601String(),
    'description': ShellLog.maskMessage('${exit['description'] ?? ''}'),
    'trace': ShellLog.maskTrace('${exit['trace'] ?? ''}'),
  });
}

Engine? _engine;
Future<String>? _started;
int _attempt = 0;

/// The way of the engine to the safe storage; it lives as long as the engine.
final PythonBridge _secrets = PythonBridge()
  ..messages.listen((question) async {
    _secrets.send(await const SecretStore().answer(question));
  });

Future<String> startEngine() async {
  final clock = Stopwatch()..start();
  // One engine for the life of the app: "Try again" must know the first start.
  final data = await getApplicationSupportDirectory();
  if (_attempt++ == 0) _log.open(data);
  final engine = _engine ??= Engine(
    dataDir: data,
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
  try {
    final version = await engine.start(release: kReleaseMode);
    _log.event('INFO', 'engine_ready', {
      'engineReadyMs': clock.elapsedMilliseconds,
    });
    return version;
  } on EngineNotReady catch (e) {
    _log.event('ERROR', 'engine_start_failed', {
      'attempt': _attempt,
      'reason': e.reason,
    });
    rethrow;
  }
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

  late final GoRouter _router = createRouter(
    {
      // Empty until each feature brings its page (steps 7 to 18).
      for (final path in [...AppRoute.menu, ...AppRoute.more])
        path: (context) => const SizedBox.expand(),
      AppRoute.watchlist: (context) => const WatchlistPage(),
    },
    addBond: const WatchlistAddBond(),
    sync: const WatchlistSync(),
  );

  @override
  void initState() {
    super.initState();
    _router.routerDelegate.addListener(_note);
  }

  void _note() =>
      _log.route(_router.routerDelegate.currentConfiguration.fullPath);

  @override
  void dispose() {
    _router.routerDelegate.removeListener(_note);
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
    builder: (context, pages) => FocusRing(
      child: FutureBuilder<String>(
        future: _start,
        builder: (context, state) {
          final failed =
              state.connectionState == ConnectionState.done && state.hasError;
          // Only a debug build on the Developer's phone can leave the lock out; a release build never does.
          const noLock =
              kDebugMode && bool.fromEnvironment('DKBT_TEST_WITHOUT_LOCK');
          final page = failed
              ? FaultPage(
                  storageFull: switch (state.error) {
                    EngineNotReady(:final reason) => reason == storageFull,
                    _ => false,
                  },
                  onRetry: () => setState(() {
                    _start = widget.startEngine();
                  }),
                )
              : pages!;
          final shown = noLock
              ? page
              : AppLock(
                  unlock: widget.unlock,
                  nothingPrivate: failed,
                  child: page,
                );
          return kReleaseMode
              ? shown
              : Banner(
                  message: 'TEST',
                  location: BannerLocation.topStart,
                  child: shown,
                );
        },
      ),
    ),
  );
}
