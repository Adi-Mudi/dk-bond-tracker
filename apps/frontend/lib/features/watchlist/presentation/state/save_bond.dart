import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/risk_wait.dart';

/// What the owner wants to save.
@immutable
class BondForm {
  const BondForm({
    required this.site,
    required this.own,
    required this.input,
    this.emptied = false,
  });

  final BondFacts site;
  final OwnValues own;
  final OwnerInput input;

  /// The owner took the last own value away.
  final bool emptied;

  String get isin => site.isin;

  @override
  bool operator ==(Object other) =>
      other is BondForm &&
      other.isin == isin &&
      other.own == own &&
      other.emptied == emptied &&
      other.input == input;

  @override
  int get hashCode => Object.hash(isin, own, input, emptied);
}

/// The wait before a riskier bond is saved.
@immutable
class RiskWait {
  const RiskWait({
    required this.isin,
    required this.rating,
    required this.left,
    this.company,
  });

  final String isin;
  final RiskyRating rating;
  final int left;
  final String? company;

  bool get over => left == 0;

  RiskWait after(int seconds) =>
      RiskWait(isin: isin, rating: rating, left: seconds, company: company);
}

@immutable
class SaveView {
  const SaveView({
    this.busy = false,
    this.answer,
    this.wait,
    this.window = false,
  });

  final bool busy;

  /// Why the last Save did not store the bond.
  final SaveOutcome? answer;
  final RiskWait? wait;

  /// The window over the form is open.
  final bool window;

  bool get counting => wait != null && !wait!.over;
  bool get canSave => !busy && !counting;
}

class SaveController extends Notifier<SaveView> {
  Timer? _second;

  /// One key for one content: a repeat after a lost answer stores nothing twice.
  ({BondForm form, WaitGroup? confirmed, String key})? _sent;

  /// What the owner confirmed in the window; it still counts for Try again.
  WaitGroup? _confirmed;

  /// The form of the last Save; its answer stays until something changes.
  BondForm? _last;

  @override
  SaveView build() {
    ref.onDispose(() => _second?.cancel());
    return const SaveView();
  }

  /// Gives back the id of the saved bond, or null.
  Future<String?> save(BondForm form) =>
      state.canSave ? _send(form) : Future.value();

  /// "I understand, save anyway": only after the wait.
  Future<String?> confirm(BondForm form) {
    final wait = state.wait;
    if (state.busy || wait == null || !wait.over || wait.isin != form.isin) {
      return Future.value();
    }
    _confirmed = wait.rating.group;
    return _send(form, confirmed: _confirmed);
  }

  /// The same Save again; a confirmation that was given still counts.
  Future<String?> again(BondForm form) =>
      state.busy ? Future.value() : _send(form, confirmed: _confirmed);

  /// Save changes: no wait.
  Future<String?> change(SavedBond bond, BondForm form) {
    if (state.busy) return Future.value();
    return _run(
      form,
      () => ref
          .read(watchlistRepositoryProvider)
          .change(bond, own: form.own, input: form.input, key: _key(form)),
    );
  }

  Future<String?> _send(BondForm form, {WaitGroup? confirmed}) => _run(
    form,
    () => ref
        .read(watchlistRepositoryProvider)
        .save(
          isin: form.isin,
          own: form.own,
          input: form.input,
          confirmed: confirmed,
          key: _key(form, confirmed: confirmed),
          emptied: form.emptied,
        ),
  );

  String _key(BondForm form, {WaitGroup? confirmed}) {
    final sent = _sent;
    if (sent != null && sent.form == form && sent.confirmed == confirmed) {
      return sent.key;
    }
    final key = ref.read(newKeyProvider)();
    _sent = (form: form, confirmed: confirmed, key: key);
    return key;
  }

  Future<String?> _run(
    BondForm form,
    Future<SaveOutcome> Function() call,
  ) async {
    _last = form;
    state = SaveView(busy: true, wait: state.wait);
    final outcome = await call();
    if (!ref.mounted) return null;
    switch (outcome) {
      case Saved(:final id):
        reset();
        return id;
      case RiskNotConfirmed(:final rating):
        _ask(form, rating);
      case SaveFailed():
        state = SaveView(answer: outcome, wait: state.wait);
      case _:
        // A refusal is an answer: the next Save is a new one.
        _sent = null;
        state = SaveView(answer: outcome, wait: state.wait);
    }
    return null;
  }

  /// Opens the window; a wait that is over is not started again.
  void _ask(BondForm form, RiskyRating risky) {
    _confirmed = null;
    final wait = state.wait;
    if (wait == null || wait.isin != form.isin || _worse(risky, wait.rating)) {
      _count(_waitFor(form, risky), window: true);
    } else {
      state = SaveView(wait: wait, window: true);
    }
  }

  RiskWait _waitFor(BondForm form, RiskyRating risky) => RiskWait(
    isin: form.isin,
    rating: risky,
    left: risky.group.seconds,
    company: form.own.over(form.site).company,
  );

  static bool _worse(RiskyRating one, RiskyRating than) =>
      one.group.index > than.group.index;

  void _count(RiskWait wait, {required bool window}) {
    _second?.cancel();
    state = SaveView(wait: wait, window: window, answer: state.answer);
    _second = Timer.periodic(const Duration(seconds: 1), (timer) {
      final now = state.wait!;
      state = SaveView(
        busy: state.busy,
        answer: state.answer,
        wait: now.after(now.left - 1),
        window: state.window,
      );
      if (state.wait!.over) timer.cancel();
    });
  }

  /// Go back: the countdown goes on inside the Save button.
  void goBack() => state = SaveView(busy: state.busy, wait: state.wait);

  void dismiss() => state = SaveView(wait: state.wait, window: state.window);

  /// The form changed: another ISIN ends the wait, a worse group starts it
  /// anew. [form] is null while no bond is known for [isin].
  void edited(String isin, BondForm? form) {
    if (state.busy) return;
    final wait = state.wait;
    if ((wait != null && wait.isin != isin) ||
        (_last != null && _last!.isin != isin)) {
      reset();
      return;
    }
    if (form == null || form == _last) return;
    // The names of the empty boxes stay until each of them is filled.
    if (state.answer != null && state.answer is! DetailsMissing) {
      state = SaveView(wait: wait, window: state.window);
    }
    if (wait == null) return;
    final risky = riskyRating(form.site, form.own);
    if (risky == null || !_worse(risky, wait.rating)) return;
    _confirmed = null;
    if (wait.over) {
      leave();
    } else {
      _count(_waitFor(form, risky), window: state.window);
    }
  }

  /// The app was left: the next Save starts the full time.
  void leave() {
    _second?.cancel();
    if (state.wait == null) return;
    state = SaveView(busy: state.busy, answer: state.answer);
  }

  void reset() {
    _second?.cancel();
    _sent = null;
    _last = null;
    _confirmed = null;
    state = const SaveView();
  }
}

final saveProvider = NotifierProvider<SaveController, SaveView>(
  SaveController.new,
  dependencies: const [],
);
