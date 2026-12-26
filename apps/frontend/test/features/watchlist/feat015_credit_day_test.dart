import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_risk_test.dart' show box, inBox, show;

/// A fact is shown, never typed: no field to type in stands inside its box.
void main() {
  testWidgets('FEAT-015 TC-1: the credit day is read-only with its help text', (
    tester,
  ) async {
    await show(tester, {'payoutCycle': 'monthly', 'creditDay': 17});
    expect(inBox('Interest Credit Day', '17'), findsOne);
    expect(
      find.descendant(
        of: box('Interest Credit Day'),
        matching: find.byType(EditableText),
      ),
      findsNothing,
    );
    expect(
      find.text(
        'Day of the month when the interest is paid to your bank account.',
      ),
      findsOne,
    );
  });
}
