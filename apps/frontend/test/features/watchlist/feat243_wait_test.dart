import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/risk_wait.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm, unknown;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat018_target_fields_test.dart' show quantity, type;
import 'feat242_own_values_test.dart' show choose, tapOn;
import 'watchlist_fake.dart';

const care = Agency('care');
const RiskyRating bbb = (
  group: WaitGroup.riskier,
  grade: 'BBB',
  agency: care,
  unrated: false,
  noEndDate: false,
);
const RiskyRating bbPlus = (
  group: WaitGroup.high,
  grade: 'BB+',
  agency: care,
  unrated: false,
  noEndDate: false,
);

final save = find.widgetWithText(FilledButton, 'Save to Watchlist');
final confirm = find.text('I understand, save anyway');
final goBack = find.text('Go back');

Finder counting(int seconds) => find.text('Save anyway in $seconds seconds');
Finder inButton(int seconds) =>
    find.text('Save to Watchlist in $seconds seconds');

/// The form after Fetch and a first tap on Save.
Future<FakeWatchlist> askToSave(
  WidgetTester tester, {
  RiskyRating risky = bbb,
  String rating = 'BBB',
  bool still = true,
}) async {
  final list = FakeWatchlist()
    ..outcomes = [RiskNotConfirmed(risky), const Saved('b1')];
  await openAddForm(
    tester,
    FakeEngine(
      (request) async => ok({
        ...answer(request.url.queryParameters['isin']!),
        'rating': rating,
        'agency': 'care',
        'unrated': false,
      }),
    ),
    watchlist: list,
    still: still,
  );
  await fetchIsin(tester, found);
  await tester.pumpAndSettle();
  await tapSave(tester);
  return list;
}

Future<void> tapSave(WidgetTester tester) async {
  await tester.ensureVisible(save);
  await tester.pump();
  await tester.tap(save);
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 300));
}

Future<void> leaveWindow(WidgetTester tester) async {
  await tester.tap(goBack);
  await settle(tester);
}

/// The window has gone; the countdown goes on.
Future<void> settle(WidgetTester tester) async {
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 300));
  await tester.pump();
}

Future<void> wait(WidgetTester tester, int seconds) async {
  for (var second = 0; second < seconds; second++) {
    await tester.pump(const Duration(seconds: 1));
  }
  await tester.pump(const Duration(milliseconds: 300));
}

void main() {
  test('FEAT243 AC1 TC11 which rating asks for which wait', () {
    WaitGroup? group(String? rating, {bool unrated = false}) => riskyRating(
      BondFacts(isin: found, rating: rating, unrated: unrated),
      OwnValues.none,
    )?.group;
    for (final fine in ['AAA', 'AA-', 'A', 'A-', 'A-(CE)', 'A-(SO)']) {
      expect(group(fine), isNull, reason: fine);
    }
    for (final one in ['BBB+', 'BBB', 'BBB-', 'BBB-(CE)']) {
      expect(group(one), WaitGroup.riskier, reason: one);
    }
    for (final one in ['BB+', 'BB(CE)', 'B', 'CCC', 'C-', 'D', null, 'xyz']) {
      expect(group(one), WaitGroup.high, reason: '$one');
    }
    expect(group(null, unrated: true), WaitGroup.high);
    expect(WaitGroup.riskier.seconds, 15);
    expect(WaitGroup.high.seconds, 30);
  });

  test('FEAT243 AC2 TC12 the worse of the website and the owner counts', () {
    OwnValues own(String? grade) => OwnValues.none.put(Fact.rating, (
      grade: grade,
      agency: grade == null ? null : care,
    ));
    const good = BondFacts(isin: found, rating: 'AA', agency: care);
    const bad = BondFacts(isin: found, rating: 'BB+', agency: care);
    expect(riskyRating(good, own('AAA')), isNull);
    expect(riskyRating(good, own('BBB'))!.group, WaitGroup.riskier);
    expect(riskyRating(good, own(null))!.unrated, isTrue);
    expect(riskyRating(bad, own('AAA'))!.grade, 'BB+');
    expect(riskyRating(bad, own('D'))!.grade, 'D');
    expect(
      riskyRating(const BondFacts(isin: found), own('AAA'))!.group,
      WaitGroup.high,
      reason: 'the rating of the website is not known',
    );
  });

  test('FEAT243 AC1 TC13 one rule for a government bond', () {
    for (final isin in ['IN0020200294', 'IN1520200294', found]) {
      for (final type in ['government', 'ncd']) {
        final risky = riskyRating(
          BondFacts(isin: isin, issuerType: type, unrated: true),
          OwnValues.none.put(Fact.issuerType, 'government'),
        );
        expect(risky!.group, WaitGroup.high, reason: '$isin $type');
      }
    }
  });

  test('FEAT243 AC10 TC27 a bond without an end date waits 30 seconds', () {
    final never = OwnValues.none.put(Fact.maturityDate, (day: null));
    final dated = OwnValues.none.put(Fact.maturityDate, (
      day: DateTime.utc(2032, 1, 19),
    ));
    const good = BondFacts(isin: found, rating: 'AAA', agency: care);
    const endless = BondFacts(
      isin: found,
      rating: 'AAA',
      agency: care,
      noEndDate: true,
    );
    expect(riskyRating(good, OwnValues.none), isNull);
    for (final (site, own) in [
      (endless, OwnValues.none),
      (endless, dated),
      (good, never),
    ]) {
      final risky = riskyRating(site, own)!;
      expect((risky.group, risky.noEndDate), (WaitGroup.high, true));
      expect(risky.grade, isNull, reason: 'the rating asks for nothing');
    }
    const low = BondFacts(isin: found, rating: 'BB+', agency: care);
    expect(riskyRating(low, never)!.grade, 'BB+');
  });

  testWidgets('FEAT243 AC10 TC28 the window of a bond without an end date', (
    tester,
  ) async {
    await askToSave(
      tester,
      rating: 'AAA',
      risky: (
        group: WaitGroup.high,
        grade: 'AAA',
        agency: care,
        unrated: false,
        noEndDate: true,
      ),
    );
    expect(find.text('High risk bond: No end date'), findsOne);
    expect(
      find.text(
        'This bond never ends. You get your money back only if the company '
        'pays it back early, or if you sell it.',
      ),
      findsOne,
    );
    expect(
      find.text('High risk: you may not get your money back.'),
      findsNothing,
    );
    expect(counting(30), findsOne);
    await leaveWindow(tester);
    await wait(tester, 30);
  });

  testWidgets('FEAT243 AC5 TC14 the orange window counts 15 seconds', (
    tester,
  ) async {
    final list = await askToSave(tester);
    expect(find.text('Riskier bond: BBB'), findsOne);
    expect(find.text('Rating BBB · CARE'), findsOne);
    expect(
      find.text(
        'BBB is riskier than A. '
        'In bad times the company may have trouble paying you.',
      ),
      findsOne,
    );
    expect(list.saves.single.confirmed, isNull);
    expect(counting(15), findsOne);
    await wait(tester, 14);
    expect(find.text('Save anyway in 1 second'), findsOne);
    expect(confirm, findsNothing);
    await wait(tester, 1);
    expect(confirm, findsOne);
    expect(list.saves, hasLength(1), reason: 'nothing is saved by itself');
    await tester.tap(confirm);
    await tester.pumpAndSettle();
    expect(list.saves.last.confirmed, WaitGroup.riskier);
    expect(find.text('Saved to Watchlist'), findsOne);
  });

  testWidgets('FEAT243 AC5 TC15 the red windows count 30 seconds', (
    tester,
  ) async {
    for (final (risky, title, fact, why) in [
      (
        bbPlus,
        'High risk bond: BB+',
        'Rating BB+ · CARE',
        'High risk: you may not get your money back.',
      ),
      (
        (
          group: WaitGroup.high,
          grade: null,
          agency: null,
          unrated: true,
          noEndDate: false,
        ),
        'High risk bond: Unrated',
        'No agency has rated this bond',
        'Treat it as high risk.',
      ),
      (
        (
          group: WaitGroup.high,
          grade: null,
          agency: null,
          unrated: false,
          noEndDate: false,
        ),
        'High risk bond: rating not known',
        'Rating not known',
        'No website told the rating. Treat it as high risk.',
      ),
    ]) {
      await askToSave(tester, risky: risky);
      expect(find.text(title), findsOne);
      expect(find.text(fact), findsWidgets);
      expect(find.text(why), findsWidgets);
      expect(counting(30), findsOne);
      await tester.tap(goBack);
      await tester.pumpAndSettle();
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets(
    'FEAT243 AC6 TC16 Go back: the button counts on, no second wait',
    (tester) async {
      final list = await askToSave(tester);
      await wait(tester, 5);
      await leaveWindow(tester);
      expect(find.text('Riskier bond: BBB'), findsOne);
      expect(save, findsNothing);
      await type(tester, quantity, '200');
      await wait(tester, 12);
      expect(save, findsOne);
      expect(find.text('Riskier bond: BBB'), findsOne);
      list.outcomes = [const RiskNotConfirmed(bbb), const Saved('b1')];
      await tapSave(tester);
      expect(confirm, findsOne);
      await tester.tap(confirm);
      await tester.pumpAndSettle();
      expect(list.saves.last.input.quantity, 200);
      expect(list.saves.last.confirmed, WaitGroup.riskier);
    },
  );

  testWidgets('FEAT243 AC6 TC26 the box under Save stays during the wait', (
    tester,
  ) async {
    await askToSave(tester);
    final bought = find.text('I already bought this bond');
    final cancel = find.text('Cancel');
    double gap() => tester.getTopLeft(cancel).dy - tester.getTopLeft(bought).dy;
    expect(counting(15), findsOne);
    expect(bought, findsOne);
    final before = gap();
    await leaveWindow(tester);
    expect(inButton(15), findsOne);
    expect(bought, findsOne);
    expect(gap(), before);
    await wait(tester, 15);
    expect(save, findsOne);
    expect(bought, findsOne);
    expect(gap(), before);
  });

  testWidgets('FEAT243 AC7 TC17 another ISIN ends the wait', (tester) async {
    final list = await askToSave(tester);
    await leaveWindow(tester);
    await fetchIsin(tester, unknown);
    await tester.pumpAndSettle();
    expect(find.textContaining('Save to Watchlist in'), findsNothing);
    list.outcomes = [const RiskNotConfirmed(bbb)];
    await tapSave(tester);
    expect(counting(15), findsOne);
    await tester.tap(goBack);
    await tester.pumpAndSettle();
  });

  testWidgets(
    'FEAT243 AC7 TC18 a worse own rating waits anew, a better one not',
    (tester) async {
      await askToSave(tester);
      await wait(tester, 5);
      await leaveWindow(tester);
      await choose(tester, 'Rating', 'AAA');
      expect(find.text('Riskier bond: BBB'), findsOne);
      await choose(tester, 'Rating', 'D');
      expect(find.text('High risk bond: D'), findsOne);
      await wait(tester, 20);
      expect(find.textContaining('Save to Watchlist in'), findsOne);
      await wait(tester, 10);
      expect(save, findsOne);
    },
  );

  testWidgets('FEAT243 AC8 TC19 leaving the app or the form ends the wait', (
    tester,
  ) async {
    final list = await askToSave(tester);
    await wait(tester, 5);
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    await tester.pumpAndSettle();
    expect(goBack, findsNothing);
    expect(save, findsOne);
    list.outcomes = [const RiskNotConfirmed(bbb)];
    await tapSave(tester);
    expect(counting(15), findsOne);
    await leaveWindow(tester);
    await tapOn(tester, find.text('LEDGER'));
    await tapOn(tester, find.text('ADD FORM'));
    expect(find.textContaining('Save to Watchlist in'), findsNothing);
    expect(save, findsOne);
  });

  testWidgets('FEAT243 AC8 TC20 turning the phone and Back', (tester) async {
    await askToSave(tester);
    await wait(tester, 5);
    tester.view.physicalSize = const Size(2400, 1100);
    addTearDown(tester.view.reset);
    await tester.pump();
    expect(counting(10), findsOne);
    await tester.binding.handlePopRoute();
    await settle(tester);
    expect(goBack, findsNothing);
    expect(inButton(10), findsOne);
    await wait(tester, 10);
  });

  testWidgets('FEAT243 AC9 TC21 Try again after the wait has no wait', (
    tester,
  ) async {
    final list = await askToSave(tester);
    await wait(tester, 15);
    list.outcomes = [const SaveFailed(), const Saved('b1')];
    await tester.tap(confirm);
    await tester.pumpAndSettle();
    expect(find.text('Could not save the bond'), findsOne);
    await tapOn(tester, find.widgetWithText(FilledButton, 'Try again'));
    expect(list.saves.last.confirmed, WaitGroup.riskier);
    expect(list.saves.last.key, list.saves[list.saves.length - 2].key);
    expect(find.text('Saved to Watchlist'), findsOne);
  });

  testWidgets('FEAT243 AC9 TC22 a rating that fell meanwhile asks again', (
    tester,
  ) async {
    final list = await askToSave(tester);
    await wait(tester, 15);
    list.outcomes = [const RiskNotConfirmed(bbPlus), const Saved('b1')];
    await tester.tap(confirm);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('High risk bond: BB+'), findsOne);
    expect(counting(30), findsOne);
    await leaveWindow(tester);
    await wait(tester, 30);
  });

  testWidgets('FEAT243 XC1 TC23 TalkBack words of the window', (tester) async {
    final handle = tester.ensureSemantics();
    await askToSave(tester, risky: bbPlus);
    expect(find.bySemanticsLabel('High risk bond: BB plus'), findsOne);
    expect(find.bySemanticsLabel('Rating BB plus · CARE'), findsOne);
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await leaveWindow(tester);
    await wait(tester, 30);
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT243 XC2 TC24 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 700);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await askToSave(tester, risky: bbPlus);
      expect(tester.takeException(), isNull);
      await tester.ensureVisible(goBack);
      await tester.pump();
      await leaveWindow(tester);
      expect(tester.takeException(), isNull);
      await wait(tester, 30);
    });
  });
}
