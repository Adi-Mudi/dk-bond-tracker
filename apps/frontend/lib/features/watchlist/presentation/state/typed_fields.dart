import 'package:flutter/widgets.dart';

class TypedField {
  final text = TextEditingController();
  final focus = FocusNode();

  void dispose() {
    focus.dispose();
    text.dispose();
  }
}

/// What the owner types into the add form besides the ISIN; Fetch never writes here.
class TypedFields {
  final expectedYield = TypedField();

  void dispose() => expectedYield.dispose();
}
