import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_risk_test.dart' show box, inBox, show;

/// A fact is shown, never typed: no field to type in stands inside its box.
void main() {
  testWidgets('FEAT-014 TC-1: issuer type, listing and maturity fill in', (
    tester,
  ) async {
    await show(tester, {
      'issuerType': 'nbfc',
      'listingStatus': 'unlisted',
      'maturityDate': '2031-03-07',
    });
    const facts = {
      'Issuer Type': 'NBFC',
      'Listing Status': 'Unlisted',
      'Maturity Date': '07 Mar 2031',
    };
    for (final MapEntry(key: label, value: value) in facts.entries) {
      expect(inBox(label, value), findsOne, reason: label);
      expect(
        find.descendant(of: box(label), matching: find.byType(EditableText)),
        findsNothing,
      );
    }
  });
}
