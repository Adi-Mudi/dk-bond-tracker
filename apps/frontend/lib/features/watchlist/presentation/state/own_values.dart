import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/domain/entities/own_values.dart';

@immutable
class OwnEdits {
  const OwnEdits({
    this.isin,
    this.own = OwnValues.none,
    this.open,
    this.wrong = false,
    this.emptied = false,
  });

  /// The bond the own values belong to.
  final String? isin;
  final OwnValues own;

  /// The one box that is open for typing.
  final Fact? open;

  /// A wrong text stands in the open box.
  final bool wrong;

  /// The owner took the last own value away; it must not come back at Save.
  final bool emptied;
}

class OwnValuesController extends Notifier<OwnEdits> {
  OwnValuesController([this._start = const OwnEdits()]);

  final OwnEdits _start;

  @override
  OwnEdits build() => _start;

  /// A Fetch of the same ISIN keeps the own values, of another one clears them.
  void fetching(String isin) => state = OwnEdits(
    isin: isin,
    own: state.isin == isin ? state.own : OwnValues.none,
    emptied: state.isin == isin && state.emptied,
  );

  void start(String isin, OwnValues saved) =>
      state = OwnEdits(isin: isin, own: saved);

  void clear() => state = const OwnEdits();

  /// Opens one box; not while another one holds a wrong text.
  void open(Fact fact) {
    if (state.wrong && state.open != fact) return;
    state = OwnEdits(
      isin: state.isin,
      own: state.own,
      open: fact,
      emptied: state.emptied,
    );
  }

  void wrong({required bool wrong}) {
    if (state.open == null || state.wrong == wrong) return;
    state = OwnEdits(
      isin: state.isin,
      own: state.own,
      open: state.open,
      wrong: wrong,
      emptied: state.emptied,
    );
  }

  /// Closes the open box and keeps the earlier value.
  void leave() => state = OwnEdits(
    isin: state.isin,
    own: state.own,
    emptied: state.emptied,
  );

  void put(Fact fact, Object? value) {
    final own = state.own.put(fact, value);
    state = OwnEdits(
      isin: state.isin,
      own: own,
      emptied: own.isEmpty && (state.emptied || !state.own.isEmpty),
    );
  }
}

final ownValuesProvider = NotifierProvider<OwnValuesController, OwnEdits>(
  OwnValuesController.new,
  dependencies: const [],
);
