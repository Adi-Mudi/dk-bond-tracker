import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_view.dart';
import 'package:app/features/watchlist/presentation/widgets/remove_window.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show box, colorOf, inBox;
import 'feat018_target_fields_test.dart' show amount, quantity, type, typed;
import 'feat020_broker_test.dart' show broker;
import 'feat022_ledger_test.dart' show fourBonds, infra, openLedger;
import 'feat022_ledger_test.dart' as ledger show list;
import 'feat242_own_values_test.dart' show tapOn, typeOwn;
import 'watchlist_fake.dart';

const care = Agency('care');
final facts = BondFacts(
  isin: 'INE000Y05678',
  company: 'Example Infra Limited',
  rating: 'AA-',
  agency: care,
  unrated: false,
  couponPercent: 9.1,
  faceValueMinor: 100000000,
  payoutCycle: 'atMaturity',
  issuerType: 'corporate_bond',
  listingStatus: 'listed',
  maturityDate: DateTime.utc(2030, 3, 31),
  secured: false,
  ratingSignals: [
    RatingSignal(
      agency: care,
      kind: SignalKind.lowered,
      from: 'AA',
      to: 'AA-',
      on: DateTime.utc(2026, 10, 9),
    ),
  ],
);
final saved = SavedBond(
  id: 'b1',
  site: facts,
  version: '"v1"',
  input: const OwnerInput(
    expectedYield: 9.4,
    targetMinor: 100000000,
    quantity: 1,
    broker: 'GoldenPi',
    note: 'Seen at GoldenPi',
  ),
);

final dots = find.byTooltip('More actions');
final hold = find.byType(HoldButton);

/// A finger that stays while the app draws at its usual pace.
Future<void> stay(WidgetTester tester, int milliseconds) async {
  const frame = 20;
  for (var gone = 0; gone < milliseconds; gone += frame) {
    await tester.pump(const Duration(milliseconds: frame));
  }
}

/// Types the ISIN one character after the other, as a person does.
Future<void> keys(WidgetTester tester, String text) async {
  await tester.enterText(isinToType, '');
  for (var end = 1; end <= text.length; end++) {
    await tester.enterText(isinToType, text.substring(0, end));
  }
}

final ledgerList = ledger.list;
final isinToType = find.descendant(
  of: find.byType(Dialog),
  matching: find.byType(TextField),
);

void main() {
  late FakeWatchlist list;
  setUp(() => list = fourBonds()..stored = {'b1': saved});

  Future<void> openDetails(WidgetTester tester) async {
    await openLedger(tester, list);
    await tapOn(tester, find.text('Details').first);
  }

  Future<void> openRemove(WidgetTester tester) async {
    await openDetails(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Remove from Watchlist'));
  }

  testWidgets('FEAT026 AC2 TC31 everything about one saved bond', (
    tester,
  ) async {
    await openDetails(tester);
    for (final text in [
      'Example Infra Limited',
      'INE000Y05678',
      'GoldenPi',
      'Danger: CARE lowered it',
      'Bond facts',
      '9.10%',
      'Corporate bond',
      'Listed',
      '31 Mar 2030',
      'Unsecured',
      'Your plan',
      '9.40%',
      'Seen at GoldenPi',
    ]) {
      expect(find.text(text), findsOne, reason: text);
    }
    expect(
      find.text('At maturity'),
      findsNWidgets(2),
      reason: 'Payout Cycle and Interest Credit Day',
    );
    await tapOn(tester, find.byTooltip('Show amounts'));
    expect(find.text('₹\u00a010,00,000'), findsNWidgets(3));
    expect(inBox('Rating', 'AA-'), findsOne);
    expect(box('Rating Agency'), findsOne);
    expect(find.byTooltip('Edit Rating'), findsNothing);
    expect(find.byType(FloatingActionButton), findsNothing);
    expect(find.text('ADD FORM'), findsNothing);
    await tapOn(tester, find.byTooltip('Back'));
    expect(find.byType(Ledger), findsOne);
  });

  testWidgets('FEAT246 AC7 TC46 Details shows a dash for an unknown day', (
    tester,
  ) async {
    list.stored = {
      'b1': SavedBond(
        id: 'b1',
        site: BondFacts(
          isin: facts.isin,
          payoutCycle: 'monthly',
          maturityDate: DateTime.utc(2030, 3, 15),
        ),
      ),
    };
    await openDetails(tester);
    final day = find.ancestor(
      of: find.text('Interest Credit Day'),
      matching: find.byType(Row),
    );
    expect(find.descendant(of: day.first, matching: find.text('—')), findsOne);
    expect(find.text('15'), findsNothing);
  });

  testWidgets('FEAT026 AC2 TC36 Details shows the asset cover', (tester) async {
    for (final (cover, text, color) in const [
      (AssetCover(percent: 110), '110% covered', AppColor.success),
      (AssetCover(percent: 80), '80% covered', AppColor.warning),
      (AssetCover(percent: 60), '60% covered', AppColor.error),
      (null, 'Cover not known', AppColor.warning),
    ]) {
      list.stored = {
        'b1': SavedBond(
          id: 'b1',
          site: BondFacts(isin: facts.isin, secured: true, assetCover: cover),
        ),
      };
      await openDetails(tester);
      expect(find.text('Secured'), findsOne);
      expect(find.text(text), findsOne);
      expect(colorOf(tester, text), color);
      expect(
        find.text('Low asset cover'),
        text.startsWith('60') ? findsOne : findsNothing,
      );
      await tester.pumpWidget(const SizedBox());
    }
    list.stored = {
      'b1': SavedBond(
        id: 'b1',
        site: BondFacts(isin: facts.isin, secured: false),
        own: OwnValues.none.put(Fact.secured, true),
      ),
    };
    await openDetails(tester);
    expect(find.textContaining('overed'), findsNothing);
    expect(find.text('Cover not known'), findsNothing);
  });

  testWidgets('FEAT026 AC2 TC37 Back keeps the place in the ledger', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412 * 3, 700 * 3);
    addTearDown(tester.view.reset);
    await openLedger(tester, list);
    ScrollPosition place() =>
        tester.state<ScrollableState>(ledgerList).position;
    place().jumpTo(300);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Details').hitTestable().first);
    await tester.pumpAndSettle();
    await tapOn(tester, find.byTooltip('Back'));
    expect(place().pixels, 300);
    await tester.tap(find.byTooltip('Add bond'));
    await tester.pumpAndSettle();
    await tapOn(tester, find.text('LEDGER 4'));
    expect(place().pixels, 0, reason: 'only Back from Details keeps it');
  });

  testWidgets('FEAT026 AC2 TC32 Hide amounts in Details', (tester) async {
    await openDetails(tester);
    expect(find.text('••••'), findsNWidgets(2));
    expect(find.text('₹\u00a010,00,000'), findsOne, reason: 'the face value');
  });

  testWidgets('FEAT026 AC2 TC33 See details opens the bond of the alert', (
    tester,
  ) async {
    await openLedger(tester, list);
    await tapOn(tester, find.text('See details'));
    expect(find.text('Bond facts'), findsOne);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.byType(Ledger), findsOne);
  });

  testWidgets('FEAT026 AC2 TC34 Details could not be read', (tester) async {
    await openLedger(tester, list);
    list.broken = true;
    await tapOn(tester, find.text('Details').first);
    expect(find.text('Could not load this bond'), findsOne);
    list.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('Bond facts'), findsOne);
  });

  testWidgets('FEAT034 AC1 TC1 FEAT035 AC1 TC1 the menu, without a share', (
    tester,
  ) async {
    await openDetails(tester);
    await tapOn(tester, dots);
    Finder inMenu(String text) => find.descendant(
      of: find.byType(BottomSheet),
      matching: find.text(text),
    );
    expect(inMenu('INE000Y05678'), findsOne);
    expect(inMenu('View history'), findsOne);
    expect(inMenu('COMING SOON'), findsOne);
    expect(find.text('Edit target'), findsOne);
    expect(colorOf(tester, 'Remove from Watchlist'), AppColor.error);
    expect(
      find.descendant(
        of: find.byType(BottomSheet),
        matching: find.textContaining('hare'),
      ),
      findsNothing,
    );
    await tapOn(tester, find.text('View history'));
    expect(find.text('View history'), findsOne);
  });

  testWidgets(
    'FEAT036 AC4 TC31 FEAT037 AC1 TC1 the ISIN and 2 seconds remove',
    (tester) async {
      await openRemove(tester);
      expect(
        find.text(
          'This entry and its history are deleted. This cannot be undone. '
          'Bonds in your Portfolio are never deleted here.',
        ),
        findsOne,
      );
      expect(hold, findsNothing);
      await keys(tester, 'ine000y0');
      await tester.pump();
      expect(find.text('8 of 12'), findsOne);
      await keys(tester, 'INE000Y05679');
      await tester.pump();
      expect(find.text('This is not the ISIN of this bond.'), findsOne);
      expect(hold, findsNothing);
      await keys(tester, 'INE000Y05678');
      await tester.pumpAndSettle();
      await tester.ensureVisible(hold);
      await tester.pumpAndSettle();
      final short = await tester.startGesture(tester.getCenter(hold));
      await tester.pump();
      await stay(tester, 1960);
      await short.up();
      await tester.pumpAndSettle();
      expect(list.removed, isEmpty);
      final away = await tester.startGesture(tester.getCenter(hold));
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));
      await away.moveBy(const Offset(0, 200));
      await tester.pump(const Duration(seconds: 2));
      await away.up();
      expect(list.removed, isEmpty);
      list.pages = [const LedgerPage(rows: [], watching: 0)];
      final long = await tester.startGesture(tester.getCenter(hold));
      await tester.pump();
      await stay(tester, 2060);
      await tester.pumpAndSettle();
      await long.up();
      expect(list.removed, ['b1']);
      expect(find.text('No bonds in your watchlist yet'), findsOne);
    },
  );

  testWidgets('FEAT036 XC3 TC32 the app is left during the hold', (
    tester,
  ) async {
    await openRemove(tester);
    await keys(tester, 'INE000Y05678');
    await tester.pumpAndSettle();
    await tester.ensureVisible(hold);
    await tester.pumpAndSettle();
    final finger = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    await tester.pump(const Duration(seconds: 2));
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump(const Duration(seconds: 2));
    await finger.up();
    expect(list.removed, isEmpty);
  });

  testWidgets('FEAT036 AC4 TC37 a late frame never removes for a finger that '
      'is up', (tester) async {
    await openRemove(tester);
    await keys(tester, 'INE000Y05678');
    await tester.pumpAndSettle();
    await tester.ensureVisible(hold);
    await tester.pumpAndSettle();
    final finger = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await stay(tester, 1200);
    await tester.pump(const Duration(milliseconds: 900));
    await tester.pump(const Duration(milliseconds: 900));
    await finger.up();
    await tester.pumpAndSettle();
    expect(list.removed, isEmpty);
    final again = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await stay(tester, 1980);
    await tester.pump(const Duration(seconds: 1));
    await again.up();
    await tester.pumpAndSettle();
    expect(list.removed, isEmpty);
    final long = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await stay(tester, 2060);
    await long.up();
    await tester.pumpAndSettle();
    expect(list.removed, ['b1']);
  });

  testWidgets('FEAT036 AC5 TC33 Remove failed, then Cancel', (tester) async {
    list.removals = [false];
    await openRemove(tester);
    await keys(tester, 'INE000Y05678');
    await tester.pumpAndSettle();
    await tester.ensureVisible(hold);
    await tester.pumpAndSettle();
    final finger = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await stay(tester, 2060);
    await finger.up();
    await tester.pumpAndSettle();
    expect(find.text('Could not remove the bond. Please try again.'), findsOne);
    await tapOn(tester, find.text('Cancel'));
    expect(find.text('Bond facts'), findsOne);
  });

  testWidgets('FEAT035 AC2 TC2 Edit target changes a saved bond', (
    tester,
  ) async {
    await openDetails(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(typed(tester, quantity), '1');
    expect(typed(tester, amount), '10,00,000');
    expect(typed(tester, broker), 'GoldenPi');
    expect(find.text('I already bought this bond'), findsNothing);
    expect(find.byTooltip('Clear ISIN'), findsNothing);
    await type(tester, quantity, '2');
    await typeOwn(tester, 'Coupon (%)', '9.60');
    list.outcomes = [const ChangedMeanwhile(), const Saved('b1')];
    await tapOn(tester, find.text('Save changes'));
    expect(find.text('This bond was changed or removed meanwhile'), findsOne);
    await tapOn(tester, find.text('Save changes'));
    expect(list.changes.last.input.quantity, 2);
    expect(list.changes.last.own, OwnValues.none.put(Fact.coupon, 9.6));
    expect(find.text('Bond facts'), findsOne);
  });

  testWidgets('FEAT011 AC9 TC34 Save changes shows the refusals of the '
      'company', (tester) async {
    await openDetails(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    final button = find.text('Save changes');
    const bought =
        'You already own a bond of this company. '
        'Your core rule: one company, one bond.';
    for (final (outcome, title, help) in [
      (
        const CompanyWatched(
          isin: 'INE000X01234',
          company: 'Example Finance Limited',
        ),
        'You already watch another bond of this company',
        'Example Finance Limited. '
            'Remove it first, or add a bond of another company.',
      ),
      (const CompanyBought(), bought, null),
    ]) {
      list.outcomes = [outcome];
      await tapOn(tester, button);
      expect(find.text(title), findsOne);
      if (help != null) expect(find.text(help), findsOne);
      expect(
        tester.getRect(find.text(title)).bottom,
        lessThan(tester.getRect(button).top),
      );
      expect(find.text('Bond facts'), findsNothing, reason: 'still the form');
    }
    await type(tester, quantity, '2');
    expect(find.text(bought), findsNothing);
  });

  testWidgets('FEAT035 AC2 TC3 a bond that ended or is risky can be changed', (
    tester,
  ) async {
    list.stored = {
      'b1': SavedBond(
        id: 'b1',
        site: BondFacts(
          isin: infra.isin,
          rating: 'D',
          agency: care,
          maturityDate: DateTime.utc(2010),
        ),
      ),
    };
    await openDetails(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    await type(tester, quantity, '2');
    await tapOn(tester, find.text('Save changes'));
    expect(list.changes, hasLength(1));
    expect(find.text('Go back'), findsNothing);
  });

  testWidgets('FEAT046 AC2 TC3 Edit target has the tabs and keeps its values', (
    tester,
  ) async {
    Future<void> edit() async {
      await tapOn(tester, find.text('Details').first);
      expect(find.text('ADD FORM'), findsNothing);
      await tapOn(tester, dots);
      await tapOn(tester, find.text('Edit target'));
    }

    await openLedger(tester, list);
    await edit();
    await type(tester, quantity, '5');
    await typeOwn(tester, 'Coupon (%)', '9.60');
    await tapOn(tester, find.text('ADD FORM'));
    expect(find.text('Save changes'), findsOne);
    await tapOn(tester, find.text('LEDGER 4'));
    expect(find.byType(Ledger), findsOne);
    expect(list.changes, isEmpty);
    await tapOn(tester, find.text('ADD FORM'));
    expect(find.text('Save to Watchlist'), findsOne);
    expect(typed(tester, quantity), isEmpty);
    await tapOn(tester, find.text('LEDGER 4'));
    await edit();
    expect(typed(tester, quantity), '5');
    expect(inBox('Coupon (%)', '9.60'), findsOne);
    await tapOn(tester, find.text('Cancel'));
    expect(find.text('Bond facts'), findsOne);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(typed(tester, quantity), '5');
    await tapOn(tester, find.text('Save changes'));
    expect(list.changes.single.input.quantity, 5);
    expect(find.text('Bond facts'), findsOne);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(typed(tester, quantity), '1', reason: 'a saved draft is gone');
  });

  testWidgets('FEAT046 AC2 TC2 Back leaves Edit target, the add form stays', (
    tester,
  ) async {
    await openLedger(tester, list);
    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
    await type(tester, quantity, '77');
    await tapOn(tester, find.text('LEDGER 4'));
    await tapOn(tester, find.text('Details').first);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    await type(tester, quantity, '5');
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('Bond facts'), findsOne);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    await tapOn(tester, find.text('ADD FORM'));
    expect(typed(tester, quantity), '77');
  });

  testWidgets('FEAT036 XC4 TC34 TalkBack, touch and contrast', (tester) async {
    final handle = tester.ensureSemantics();
    await openRemove(tester);
    await keys(tester, 'INE000Y05678');
    await tester.pumpAndSettle();
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    tester.semantics.longPress(
      find.semantics.byLabel('Hold 2 seconds to remove'),
    );
    await tester.pump();
    await stay(tester, 2060);
    await tester.pumpAndSettle();
    expect(list.removed, ['b1']);
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets(
      'FEAT026 XC1 TC35 FEAT036 XC5 TC35 320 dp, letters at 200 percent',
      (tester) async {
        tester.view.physicalSize = const Size(320, 700);
        tester.view.devicePixelRatio = 1;
        tester.platformDispatcher.textScaleFactorTestValue = 2;
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        await openLedger(tester, list);
        await tapOn(tester, find.text('See details'));
        expect(tester.takeException(), isNull);
        await tapOn(tester, dots);
        expect(tester.takeException(), isNull);
        await tapOn(tester, find.text('Remove from Watchlist'));
        expect(tester.takeException(), isNull);
        await keys(tester, 'INE000Y05678');
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
      },
    );
  });
}
