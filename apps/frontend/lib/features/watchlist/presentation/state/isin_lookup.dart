import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/data/repositories/isin_lookup_repository.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/domain/usecases/look_alikes.dart';

enum LookupStage {
  idle,
  invalid,
  mistyped,
  checking,
  found,
  notFound,
  offline,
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
  final List<LookAlike> hints;

  bool get canFetch =>
      stage != LookupStage.checking && stage != LookupStage.waiting;

  bool canClear(String typed) =>
      stage != LookupStage.checking && (typed.isNotEmpty || facts != null);
}

class IsinLookupController extends Notifier<LookupView> {
  Timer? _countdown;

  @override
  LookupView build() {
    ref.onDispose(() => _countdown?.cancel());
    return const LookupView();
  }

  void edited() {
    if (state.stage == LookupStage.notFound && state.hints.isNotEmpty) {
      return _show(LookupStage.notFound);
    }
    if (state.stage == LookupStage.invalid ||
        state.stage == LookupStage.mistyped) {
      _show(LookupStage.idle);
    }
  }

  void cleared() {
    if (state.stage == LookupStage.checking) return;
    state = state.stage == LookupStage.waiting
        ? LookupView(stage: state.stage, wait: state.wait, left: state.left)
        : const LookupView();
  }

  Future<void> fetch(String typed) async {
    if (!state.canFetch) return;
    final isin = cleanIsin(typed);
    if (!hasIsinForm(isin)) return _show(LookupStage.invalid);
    if (!isValidIsin(isin)) {
      state = LookupView(
        stage: LookupStage.mistyped,
        facts: state.facts,
        hints: lookAlikes(isin),
      );
      return;
    }
    _show(LookupStage.checking);
    final outcome = await ref.read(isinLookupRepositoryProvider).lookUp(isin);
    if (!ref.mounted) return;
    switch (outcome) {
      case BondFound(:final facts):
        state = LookupView(stage: LookupStage.found, facts: facts);
      case BondUnknown():
        state = LookupView(
          stage: LookupStage.notFound,
          hints: lookAlikes(isin),
        );
      case IsinRefused():
        _show(LookupStage.invalid);
      case AskedToWait(:final seconds):
        _wait(seconds);
      case NoAnswer():
        _show(LookupStage.offline);
    }
  }

  void _show(LookupStage stage) =>
      state = LookupView(stage: stage, facts: state.facts);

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
