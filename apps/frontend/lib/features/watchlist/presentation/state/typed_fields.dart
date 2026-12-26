import 'package:flutter/widgets.dart';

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

  void dispose() {
    for (final field in [
      expectedYield,
      targetInvested,
      plannedQuantity,
      broker,
    ]) {
      field.dispose();
    }
  }
}
