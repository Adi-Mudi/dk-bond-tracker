import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/data/repositories/bond_companies_repository.dart';
import 'package:app/features/watchlist/data/repositories/isin_lookup_repository.dart';
import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/domain/usecases/isin_fixes.dart';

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
    this.hints = const [],
  });

  final LookupStage stage;
  final BondFacts? facts;
  final int wait;
  final int left;
  final List<IsinFix> hints;

  bool get canFetch =>
      stage != LookupStage.checking && stage != LookupStage.waiting;

  bool canClear(String typed) =>
      stage != LookupStage.checking && (typed.isNotEmpty || facts != null);
}

class IsinLookupController extends Notifier<LookupView> {
  Timer? _countdown;
  var _changed = false;

  @override
  LookupView build() {
    ref.onDispose(() => _countdown?.cancel());
    return const LookupView();
  }

  void edited() {
    switch (state.stage) {
      case LookupStage.checking:
        _changed = true;
        state = const LookupView(stage: LookupStage.checking);
      case LookupStage.waiting:
        state = _withoutFacts;
      case _:
        state = const LookupView();
    }
  }

  void cleared() {
    if (state.stage == LookupStage.checking) return;
    state = state.stage == LookupStage.waiting
        ? _withoutFacts
        : const LookupView();
  }

  LookupView get _withoutFacts =>
      LookupView(stage: state.stage, wait: state.wait, left: state.left);

  Future<void> fetch(String typed) async {
    if (!state.canFetch) return;
    final isin = cleanIsin(typed);
    if (!hasIsinForm(isin)) {
      return _show(LookupStage.invalid, hints: missingFixes(isin, _companies));
    }
    _changed = false;
    _show(LookupStage.checking);
    final outcome = await ref.read(isinLookupRepositoryProvider).lookUp(isin);
    if (!ref.mounted) return;
    switch (outcome) {
      case BondFound(:final facts):
        state = _changed
            ? const LookupView()
            : LookupView(stage: LookupStage.found, facts: facts);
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
        _wait(seconds);
      case NoInternet():
        _failed(LookupStage.offline);
      case NoAnswer():
        _failed(LookupStage.noAnswer);
      case AppFault():
        _failed(LookupStage.appError);
    }
  }

  BondCompanies get _companies =>
      ref.read(bondCompaniesProvider).value ?? BondCompanies.none;

  void _show(LookupStage stage, {List<IsinFix> hints = const []}) =>
      state = LookupView(stage: stage, facts: state.facts, hints: hints);

  void _failed(LookupStage stage) => _show(_changed ? LookupStage.idle : stage);

  void _wait(int seconds) {
    void show(int left) => state = left > 0
        ? LookupView(
            stage: LookupStage.waiting,
            facts: state.facts,
            wait: seconds,
            left: left,
          )
        : LookupView(facts: state.facts);
    show(seconds);
    if (seconds <= 0) return;
    _countdown = Timer.periodic(const Duration(seconds: 1), (timer) {
      show(seconds - timer.tick);
      if (timer.tick >= seconds) timer.cancel();
    });
  }
}

final isinLookupProvider = NotifierProvider<IsinLookupController, LookupView>(
  IsinLookupController.new,
);

class AddFormController extends Notifier<bool> {
  @override
  bool build() => false;

  void show({required bool form}) => state = form;
}

final addFormProvider = NotifierProvider<AddFormController, bool>(
  AddFormController.new,
);
