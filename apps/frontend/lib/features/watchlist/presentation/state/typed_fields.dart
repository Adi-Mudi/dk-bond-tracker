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
