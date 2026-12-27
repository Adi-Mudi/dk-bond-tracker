import 'package:flutter/widgets.dart';

import 'package:app/core/utils/commas.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/broker_names.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/domain/usecases/percent_slip.dart';
import 'package:app/features/watchlist/domain/usecases/quantity_slip.dart';

class TypedField {
  final text = TextEditingController();
  final focus = FocusNode();

  late final Listenable changes = Listenable.merge([text, focus]);

  void dispose() {
    focus.dispose();
    text.dispose();
  }
}

/// What the owner types into the add form besides the ISIN; Fetch never writes here.
class TypedFields {
  final expectedYield = TypedField();
  final targetInvested = TypedField();
  final plannedQuantity = TypedField();
  final broker = TypedField();
  final note = TypedField();

  /// The cursor of the one fact box that is open for typing.
  final openBox = FocusNode();
  String? _bond;

  /// The numbers belong to the bond that was found: a Fetch of another ISIN
  /// empties them, also before its answer. The broker stays.
  void fetching(String isin) {
    if (_bond == null || _bond == isin) return;
    for (final field in [expectedYield, targetInvested, plannedQuantity]) {
      field.text.clear();
    }
    _bond = null;
  }

  void found(String isin) => _bond = isin;

  List<TypedField> get _all => [
    expectedYield,
    targetInvested,
    plannedQuantity,
    broker,
    note,
  ];

  /// Every change of a text or of the cursor.
  late final Listenable changes = Listenable.merge([
    for (final field in _all) field.changes,
  ]);

  /// The first field with a wrong value, from top to bottom.
  TypedField? get firstWrong {
    if (percentSlip(expectedYield.text.text) != null) return expectedYield;
    if (moneySlip(targetInvested.text.text) != null) return targetInvested;
    if (quantitySlip(plannedQuantity.text.text) != null) return plannedQuantity;
    if (brokerTooLong(broker.text.text)) return broker;
    if (noteTooLong(note.text.text)) return note;
    return null;
  }

  OwnerInput get input => OwnerInput(
    expectedYield: double.tryParse(expectedYield.text.text.trim()),
    targetMinor: typedPaise(targetInvested.text.text),
    quantity: typedUnits(plannedQuantity.text.text),
    broker: _words(broker),
    note: _words(note),
  );

  static String? _words(TypedField field) {
    final text = field.text.text.trim();
    return text.isEmpty ? null : text;
  }

  void fill(OwnerInput saved) {
    final OwnerInput(:expectedYield, :targetMinor, :quantity) = saved;
    this.expectedYield.text.text = expectedYield == null
        ? ''
        : percent(expectedYield);
    targetInvested.text.text = targetMinor == null
        ? ''
        : typedRupees(targetMinor);
    plannedQuantity.text.text = quantity == null
        ? ''
        : indianGroups('$quantity');
    broker.text.text = saved.broker ?? '';
    note.text.text = saved.note ?? '';
  }

  void clear() {
    for (final field in _all) {
      field.text.clear();
    }
    _bond = null;
  }

  void dispose() {
    openBox.dispose();
    for (final field in _all) {
      field.dispose();
    }
  }
}
