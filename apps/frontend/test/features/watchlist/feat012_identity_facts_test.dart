import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart' show found;
import 'feat009_risk_test.dart' show box, inBox, show;

/// A fact is shown, never typed: no field to type in stands inside its box.
void main() {
  testWidgets('FEAT-012 TC-1: company, rating and agency fill themselves', (
    tester,
  ) async {
    await show(tester, {
      'company': 'Example Finance Limited',
      'rating': 'AA+',
      'agency': 'crisil',
      'unrated': false,
    });
    const facts = {
      'Company Name': 'Example Finance Limited',
      'Rating': 'AA+',
      'Rating Agency': 'CRISIL',
    };
    for (final MapEntry(key: label, value: value) in facts.entries) {
      expect(inBox(label, value), findsOne, reason: label);
      expect(
        find.descendant(of: box(label), matching: find.byType(EditableText)),
        findsNothing,
      );
    }
    expect(find.byType(EditableText), findsOne);
    expect(find.text(found), findsOne);
  });
}
