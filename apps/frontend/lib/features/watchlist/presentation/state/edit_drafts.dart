import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';

/// What the owner changed in Edit target and did not save yet.
class EditDraft {
  EditDraft(SavedBond bond) : own = bond.own {
    typed
      ..fill(bond.input)
      ..found(bond.isin);
  }

  final typed = TypedFields();
  OwnValues own;

  bool changes(SavedBond bond) =>
      typed.firstWrong != null || typed.input != bond.input || own != bond.own;
}

/// The unsaved changes of each bond; they stay until they are saved or the
/// bond is removed (WL-H6).
class EditDrafts {
  final _all = <String, EditDraft>{};

  EditDraft of(SavedBond bond) => _all[bond.id] ??= EditDraft(bond);

  OwnValues? own(String id) => _all[id]?.own;

  void forget(String id) => _all.remove(id)?.typed.dispose();

  void dispose() => [..._all.keys].forEach(forget);
}

final editDraftsProvider = Provider<EditDrafts>((ref) {
  final drafts = EditDrafts();
  ref.onDispose(drafts.dispose);
  return drafts;
});
