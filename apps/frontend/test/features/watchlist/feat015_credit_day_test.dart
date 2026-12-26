import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_risk_test.dart' show box, inBox, show;

/// A fact is shown, never typed: no field to type in stands inside its box.
void main() {
  testWidgets(
    'FEAT-015 TC-1: the credit day is read-only, without a help text',
    (tester) async {
      await show(tester, {
        'payoutCycle': 'monthly',
        'creditDay': 17,
        'nextInterestDate': '2099-01-17',
      });
      expect(inBox('Interest Credit Day', '17'), findsOne);
      expect(
        find.descendant(
          of: box('Interest Credit Day'),
          matching: find.byType(EditableText),
        ),
        findsNothing,
      );
      expect(find.textContaining('Next interest: '), findsOne);
    },
  );

  testWidgets('FEAT-015 TC-2: no help text, before and after Fetch', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    void expectNoHelp() {
      expect(find.textContaining('Day of the month'), findsNothing);
      expect(find.semantics.byLabel(RegExp('Day of the month')), findsNothing);
    }

    final engine = FakeEngine((_) async => ok(answer(found)));
    await openAddForm(tester, engine);
    expectNoHelp();
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expectNoHelp();
    handle.dispose();
  });
}
