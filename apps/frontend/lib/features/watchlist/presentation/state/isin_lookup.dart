import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';

import 'package:app/core/utils/state.dart';
import 'package:app/features/watchlist/data/repositories/bond_companies_repository.dart';
import 'package:app/features/watchlist/data/repositories/isin_lookup_repository.dart';
import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/domain/usecases/isin_fixes.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';

enum LookupStage {
  idle,
  invalid,
  checking,
  found,
  notFound,
  offline,
  noAnswer,
  appError,
  waiting,
}

@immutable
class LookupView {
  const LookupView({
    this.stage = LookupStage.idle,
    this.facts,
    this.wait = 0,
    this.left = 0,
    this.passed = 0,
    this.hints = const [],
    this.foundAt,
  });

  /// The engine keeps a bond that is only looked up for 24 hours.
  static const _kept = Duration(hours: 23);

  final LookupStage stage;
  final BondFacts? facts;
  final int wait;
  final int left;

  /// The full seconds that this Fetch already works.
  final int passed;
  final List<IsinFix> hints;

  /// When the facts came; null for those of a saved bond.
  final DateTime? foundAt;

  /// Save needs a new Fetch: the engine may no longer have the bond.
  bool isTooOld(DateTime now) =>
      foundAt != null && now.difference(foundAt!) > _kept;

  bool get canFetch => stage != LookupStage.checking && left == 0;

  bool canClear(String typed) =>
      stage != LookupStage.checking && (typed.isNotEmpty || facts != null);
}

/// The time of the phone; a test gives its own.
final nowProvider = SharedProvider<DateTime Function()>((ref) => DateTime.now);

class IsinLookupController extends Store<LookupView> {
  IsinLookupController([this._start = const LookupView()]);

  static const noAnswerWait = 60;

  final LookupView _start;
  Timer? _clock;
  var _asked = '';
  var _inField = '';

  bool get _changed => _inField != _asked;

  @override
  LookupView build() {
    ref.onDispose(() => _clock?.cancel());
    return _start;
  }

  void edited(String typed) {
    if (state.stage == LookupStage.checking) {
      _inField = cleanIsin(typed);
      state = LookupView(stage: LookupStage.checking, passed: state.passed);
    } else {
      cleared();
    }
  }

  void cleared() {
    if (state.stage == LookupStage.checking) return;
    state = state.left > 0
        ? LookupView(stage: state.stage, wait: state.wait, left: state.left)
        : const LookupView();
  }

  Future<void> fetch(String typed) async {
    if (!state.canFetch) return;
    final isin = cleanIsin(typed);
    if (!hasIsinForm(isin)) {
      return _show(LookupStage.invalid, hints: missingFixes(isin, _companies));
    }
    _asked = _inField = isin;
    _show(LookupStage.checking);
    _countUp();
    final outcome = await ref.read(isinLookupRepositoryProvider).lookUp(isin);
    if (!ref.mounted) return;
    _clock?.cancel();
    switch (outcome) {
      case BondFound(:final facts, :final own):
        state = _changed
            ? const LookupView()
            : LookupView(
                stage: LookupStage.found,
                facts: facts,
                foundAt: ref.read(nowProvider)(),
              );
        final typed = ref.read(ownValuesProvider);
        if (typed.isin == isin && typed.own.isEmpty && !own.isEmpty) {
          ref.read(ownValuesProvider.notifier).start(isin, own);
        }
      case BondUnknown():
        state = _changed
            ? const LookupView()
            : LookupView(
                stage: LookupStage.notFound,
                hints: isinFixes(isin, _companies),
              );
      case IsinRefused():
        _failed(LookupStage.invalid);
      case AskedToWait(:final seconds):
        _wait(LookupStage.waiting, seconds);
      case NoInternet():
        _failed(LookupStage.offline);
      case NoAnswer():
        _wait(_changed ? LookupStage.idle : LookupStage.noAnswer, noAnswerWait);
      case AppFault():
        _failed(LookupStage.appError);
    }
  }

  BondCompanies get _companies =>
      ref.read(bondCompaniesProvider).value ?? BondCompanies.none;

  void _show(
    LookupStage stage, {
    List<IsinFix> hints = const [],
    int passed = 0,
  }) => state = LookupView(
    stage: stage,
    facts: state.facts,
    hints: hints,
    foundAt: state.foundAt,
    passed: passed,
  );

  void _failed(LookupStage stage) => _show(_changed ? LookupStage.idle : stage);

  /// Counts from the tap, so the number is right after a stay in the background;
  /// a phone clock that is set back never stops it or lets the number fall.
  void _countUp() {
    final now = ref.read(nowProvider);
    var start = now();
    _clock?.cancel();
    _clock = Timer.periodic(const Duration(seconds: 1), (_) {
      if (now().difference(start) < Duration(seconds: state.passed)) {
        start = now().subtract(Duration(seconds: state.passed + 1));
      }
      final passed = now().difference(start).inMilliseconds / 1000;
      _show(LookupStage.checking, passed: passed.round());
    });
  }

  /// Counts to an end time, so the number is right after a stay in the
  /// background; a phone clock that is set back does not make the wait longer.
  /// With the stage idle only the button counts: the message is about another ISIN.
  void _wait(LookupStage stage, int seconds) {
    final now = ref.read(nowProvider);
    var end = now().add(Duration(seconds: seconds));
    void show(int left) => state = LookupView(
      stage: left > 0 || stage == LookupStage.noAnswer
          ? stage
          : LookupStage.idle,
      facts: state.facts,
      foundAt: state.foundAt,
      wait: seconds,
      left: left,
    );
    _clock?.cancel();
    show(math.max(0, seconds));
    if (seconds <= 0) return;
    _clock = Timer.periodic(const Duration(seconds: 1), (timer) {
      final rest = end.difference(now());
      if (rest > Duration(seconds: state.left)) {
        end = now().add(Duration(seconds: state.left - 1));
      }
      final left = end.difference(now()).inMilliseconds / 1000;
      show(math.max(0, left.ceil()));
      if (state.left == 0) timer.cancel();
    });
  }
}

final isinLookupProvider = StoreProvider<IsinLookupController, LookupView>(
  IsinLookupController.new,
  dependencies: [ownValuesProvider],
);
