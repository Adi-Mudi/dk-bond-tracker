import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/python_engine.dart';
import 'package:app/core/network/web_client.dart';
import 'package:app/core/router/app_router.dart';
import 'package:app/core/router/amounts_shown.dart';
import 'package:app/core/storage/app_folder.dart';
import 'package:app/core/storage/lock_sign.dart';
import 'package:app/core/storage/phone_lock.dart';
import 'package:app/core/storage/shell_log.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/core/widgets/focus_ring.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/features/goals/presentation/pages/goals_page.dart';
import 'package:app/features/goals/presentation/state/goals_place.dart';
import 'package:app/features/portfolio/presentation/pages/portfolio_page.dart';
import 'package:app/features/portfolio/presentation/state/holding_view.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/presentation/pages/settings_page.dart';
import 'package:app/features/watchlist/presentation/pages/watchlist_page.dart';
import 'package:app/features/watchlist/presentation/state/move_desk.dart';
import 'package:app/features/watchlist/presentation/state/sync.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/l10n/app_localizations.dart';

final ShellLog _log = ShellLog();

void main(List<String> startWords) {
  WidgetsFlutterBinding.ensureInitialized();
  _log.catchErrors();
  WidgetsBinding.instance.addPostFrameCallback((_) => logStart(_log));
  LicenseRegistry.addLicense(fontLicences);
  runApp(
    StateScope(
      overrides: [
        apiProvider.overrideWithValue(
          EngineApi(
            ApiClient(
              client: _line,
              door: () => _engine?.door,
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
        lockSignProvider.overrideWithValue(const LockSign(appFolder)),
        eyeMemoryProvider.overrideWith(
          (ref) => EyeMemory(ref.watch(apiProvider)),
        ),
      ],
      child: DkBondAlertApp(
        startEngine: () => _started = startEngine(),
        unlock: unlock,
        startWords: startWords,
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

final _line = EngineLine();
Engine? _engine;

/// Only a test puts another engine here: Python runs inside the app on a phone.
@visibleForTesting
Future<void> Function(Map<String, String> environment) runEngine = runPython;
Future<String>? _started;
int _attempt = 0;

Future<String> startEngine() async {
  final clock = Stopwatch()..start();
  // One engine for the life of the app: "Try again" must know the first start.
  final data = await appFolder();
  if (_attempt++ == 0) _log.open(data);
  final engine = _engine ??= Engine(
    dataDir: data,
    run: runEngine,
    newLock: (folder) async => _line.trust(await newIdentity(folder)),
    client: _line,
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

class DkBondAlertApp extends ReadingStatefulWidget {
  const DkBondAlertApp({
    required this.startEngine,
    required this.unlock,
    this.startWords = const [],
    super.key,
  });

  final Future<String> Function() startEngine;
  final Unlock unlock;

  /// What Android says at the start: the id of this app.
  final List<String> startWords;

  @override
  ReadingState<DkBondAlertApp> createState() => _DkBondAlertAppState();
}

class _DkBondAlertAppState extends ReadingState<DkBondAlertApp> {
  late Future<String> _start = widget.startEngine();

  late final AppRouter _router = createRouter(
    {
      // Empty until each feature brings its page (steps 7 to 18).
      for (final path in [...AppRoute.menu, ...AppRoute.more])
        path: (context) => const SizedBox.expand(),
      AppRoute.watchlist: (context) => WatchlistPage(
        onMoved: () {
          _portfolio.toStart(ref);
          ref.read(holdingViewProvider.notifier).showAll();
          _router.go(AppRoute.portfolio);
        },
        onGoals: () {
          _addGoal.close(ref);
          _router.go(AppRoute.goals);
        },
      ),
      AppRoute.portfolio: (context) => PortfolioPage(
        onAddBond: () {
          _addBond.open(ref);
          _router.go(AppRoute.watchlist);
        },
        onWatchlist: () {
          _addBond.close(ref);
          _router.go(AppRoute.watchlist);
        },
        onGoals: () {
          _addGoal.close(ref);
          _router.go(AppRoute.goals);
        },
        onGoal: _openGoal,
        onSync: () => _sync.start(ref),
      ),
      AppRoute.goals: (context) => _Goals(
        onBond: _openBond,
        onMove: (waiting) {
          ref.read(watchlistPlaceProvider.notifier).move(waiting);
          _router.go(AppRoute.watchlist);
        },
        onPortfolio: () {
          _portfolio.toStart(ref);
          _router.go(AppRoute.portfolio);
        },
        onSync: () => _sync.start(ref),
      ),
      AppRoute.settings: (context) =>
          SettingsPage(onBack: () => _router.go(AppRoute.menu.first)),
    },
    addBond: _addBond,
    addGoal: _addGoal,
    portfolio: _portfolio,
    sync: _sync,
    eye: const StoredEye(),
  );

  /// True when the owner turned the lock off or paused it. The engine alone
  /// knows it; until it has answered, the app stays locked.
  Future<bool> _mayOpen() => ref.read(appLockRepositoryProvider).mayOpen();

  static const _addBond = WatchlistAddBond();
  static const _addGoal = GoalsAdd();
  static const _portfolio = PortfolioDoor();
  static const _sync = WatchlistSync();

  /// From the page of a bond to its goal; Back leads to the bond again.
  void _openGoal(String id) {
    final from = ref.read(portfolioPlaceProvider);
    ref
        .read(goalsPlaceProvider.notifier)
        .goal(id, leave: () => _toBond(from.bondId!, from.toGoal));
    _router.go(AppRoute.goals);
  }

  /// From a goal to one of its bonds; Back leads to the goal again.
  void _openBond(String id) {
    final GoalsPlace(:goalId, :leave) = ref.read(goalsPlaceProvider);
    _toBond(id, () {
      ref.read(goalsPlaceProvider.notifier).goal(goalId!, leave: leave);
      _router.go(AppRoute.goals);
    });
  }

  void _toBond(String id, VoidCallback? toGoal) {
    ref.read(portfolioPlaceProvider.notifier).openBond(id, toGoal: toGoal);
    _router.go(AppRoute.portfolio);
  }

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
          // The TEST and DEV app open without the lock, the real app never does,
          // unless the owner turned it off or paused it.
          final noLock = opensWithoutLock(widget.startWords);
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
                  mayOpen: _mayOpen,
                  nothingPrivate: failed,
                  child: page,
                );
          final ribbon = ribbonOf(widget.startWords);
          return ribbon == null
              ? shown
              : Banner(
                  message: ribbon,
                  location: BannerLocation.topStart,
                  child: shown,
                );
        },
      ),
    ),
  );
}

/// Goals, and on top of it the way back to a move that waits.
class _Goals extends ReadingWidget {
  const _Goals({
    required this.onBond,
    required this.onMove,
    required this.onPortfolio,
    required this.onSync,
  });

  final ValueChanged<String> onBond;

  /// Gets the entry whose move waits.
  final ValueChanged<String> onMove;
  final VoidCallback onPortfolio;
  final VoidCallback onSync;

  @override
  Widget build(BuildContext context, StateReader ref) => GoalsPage(
    onBond: onBond,
    onPortfolio: onPortfolio,
    onSync: onSync,
    move: switch (ref.watch(moveDetourProvider)) {
      final waiting? => (
        onBack: () => onMove(waiting),
        onSaved: ref.read(moveDetourProvider.notifier).saved,
      ),
      null => null,
    },
  );
}
