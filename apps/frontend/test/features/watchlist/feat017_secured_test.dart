import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_risk_test.dart' show inBox, show;

void main() {
  testWidgets('FEAT-017 TC-1: a secured bond shows its value', (tester) async {
    await show(tester, {'secured': true});
    expect(inBox('Security', 'Secured'), findsOne);
    expect(find.byIcon(Icons.check_box), findsNothing);
    expect(find.textContaining('Backed by assets'), findsNothing);
  });

  testWidgets('FEAT-017 TC-2: an unknown value is never shown as secured', (
    tester,
  ) async {
    await show(tester, {'secured': null});
    expect(inBox('Security', 'Choose'), findsOne);
    expect(find.text('Secured'), findsNothing);
    expect(find.text('Asset details not known.'), findsNothing);
  });
}
