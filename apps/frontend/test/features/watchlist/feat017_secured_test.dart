import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_risk_test.dart' show show;

void main() {
  const help =
      'Backed by assets of the issuer, which are used first to repay these bondholders.';

  testWidgets('FEAT-017 TC-1: a secured bond shows its value and help text', (
    tester,
  ) async {
    await show(tester, {'secured': true});
    expect(find.text('Secured bond'), findsOne);
    expect(
      tester.widget<Icon>(find.byIcon(Icons.check_box)).semanticLabel,
      'Yes',
    );
    expect(find.text(help), findsOne);
  });

  testWidgets('FEAT-017 TC-2: an unknown value is never shown as secured', (
    tester,
  ) async {
    await show(tester, {'secured': null});
    expect(find.byIcon(Icons.check_box), findsNothing);
    expect(find.text('Secured bond'), findsOne);
  });
}
