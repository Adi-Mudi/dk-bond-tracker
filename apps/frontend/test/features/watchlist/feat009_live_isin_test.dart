@Tags(['feat009'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart' hide main;

const reliance = 'RELIANCE INDUSTRIES LIMITED';

void main() {
  late FakeEngine engine;

  setUp(() {
    engine = FakeEngine((request) async {
      final isin = request.url.queryParameters['isin']!;
      return ok(answer(isin, known: isin == found));
    });
  });

  testWidgets('FEAT009 XC21 TC77 the company shows at the 7th character', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE002');
    await tester.pump();
    expect(find.text(reliance), findsNothing);
    await tester.enterText(isinField, 'INE002Z');
    await tester.pump();
    expect(
      find.text('WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED'),
      findsOne,
    );
    await tester.enterText(isinField, 'INE002A');
    await tester.pump();
    expect(find.text(reliance), findsOne);
    expect(find.textContaining('Please check'), findsNothing);
    expect(engine.lookups, 0);
  });

  testWidgets('FEAT009 XC21 TC78 an unknown company warns, Fetch works', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE000A');
    await tester.pump();
    final warning = find.textContaining('Please check characters 4 to 7: 000A');
    expect(warning, findsOne);
    final style = tester.widget<Text>(warning).style!;
    expect(style.color, AppColor.warning);
    expect(style.fontFeatures, clearSigns);
    await fetchIsin(tester, unknown);
    await tester.pumpAndSettle();
    expect(engine.lookups, 1);
  });

  testWidgets('FEAT009 XC21 TC79 an unknown type warns at the 9th character', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE002AZ');
    await tester.pump();
    expect(find.textContaining('Please check'), findsNothing);
    await tester.enterText(isinField, 'INE002AZ8');
    await tester.pump();
    expect(
      find.textContaining('Please check characters 8 and 9: Z8'),
      findsOne,
    );
    expect(find.text(reliance), findsOne);
  });

  testWidgets('FEAT009 XC19 TC80 the counter warns at 12 with a mistake', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE934X7937');
    await tester.pump();
    expect(find.text('11 of 12'), findsOne);
    await tester.enterText(isinField, 'INE934X79373');
    await tester.pump();
    final counter = tester.widget<Text>(find.text('12 of 12 · check'));
    expect(counter.style!.color, AppColor.warning);
    await expectLater(tester, meetsGuideline(textContrastGuideline));
  });

  testWidgets('FEAT009 XC18 TC81 a missing character is offered at Fetch', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE05X07125');
    await tester.pump();
    expect(find.byType(OutlinedButton), findsNothing);
    await fetchIsin(tester, 'INE05X07125');
    await tester.pumpAndSettle();
    expect(find.text(fieldMessage), findsOne);
    expect(find.text('Character 5 was missing: letter I'), findsOne);
    expect(engine.lookups, 0);
    await tester.tap(find.text('INE0I5X07125'));
    await tester.pumpAndSettle();
    expect(engine.seen.single.url.queryParameters['isin'], 'INE0I5X07125');
  });

  testWidgets('FEAT009 XC18 TC82 the ISIN inside a pasted text is offered', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'ISIN: $found 8.5%');
    await tester.pump();
    expect(find.textContaining('must be'), findsNothing);
    expect(find.text('The ISIN in your text'), findsOne);
    await tester.tap(find.text(found));
    await tester.pumpAndSettle();
    expect(find.text(foundLabel), findsOne);
    expect(engine.lookups, 1);
  });

  for (final (typed, reason) in [
    ('INE841O07667', 'Characters 5 and 6 change places'),
    ('INE601UX07236', 'Without character 8: letter X'),
    (
      'INE8I4007667',
      'Character 5: number 1, not letter I\n'
          'Character 7: letter O, not number 0',
    ),
  ]) {
    testWidgets('FEAT009 XC18 TC83 $typed says why, at 200 % on 320 dp', (
      tester,
    ) async {
      tester.view
        ..physicalSize = const Size(320, 640)
        ..devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await openAddForm(tester, engine);
      await tester.enterText(isinField, typed);
      await tester.pump();
      expect(find.text(reason), findsOne);
      expect(tester.takeException(), isNull);
    });
  }
}
