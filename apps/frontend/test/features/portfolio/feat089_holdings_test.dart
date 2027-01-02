import 'dart:async';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/filter_chips.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';
import 'portfolio_page.dart';

Finder inCard(String company, Finder what) => find.descendant(
  of: find.ancestor(of: find.text(company), matching: find.byType(AppCard)),
  matching: what,
);

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  testWidgets(
    'FEAT088 TC1 FEAT085 two tabs, the first with the number of bonds',
    (tester) async {
      await openPortfolio(tester, store);
      expect(find.text('Holdings 5'), findsOneWidget);
      expect(find.text('Showing 5 of 5'), findsOneWidget);
      await openPayouts(tester);
      expect(find.text('Cashflow Matrix'), findsOneWidget);
    },
  );

  testWidgets(
    'FEAT088 TC2 FEAT089 a card: who, rating, kind, invested, payout',
    (tester) async {
      await openPortfolio(tester, store);
      for (final text in [
        'CRISIL A-',
        'INE000S07086',
        'Secured NCD',
        'Missed payout',
        'INVESTED',
        '₹\u00a01,00,000',
        'Monthly',
        'MISSED PAYOUT',
        'Danger',
        '15 Dec 2026',
      ]) {
        expect(
          inCard('Example Housing Limited', find.text(text)),
          findsOneWidget,
          reason: text,
        );
      }
    },
  );

  testWidgets('FEAT088 TC3 FEAT090 missed, next and last payout', (
    tester,
  ) async {
    await openPortfolio(tester, store);
    for (final (company, label, day) in [
      ('Example Energy Limited', 'NEXT PAYOUT', '25 Mar 2027'),
      ('Example Cement Limited', 'NEXT PAYOUT', '20 Feb 2027'),
      ('Example Roads Limited', 'NEXT PAYOUT', '18 Jan 2027'),
      ('Example Steel Limited', 'LAST PAYOUT', '10 Nov 2026'),
    ]) {
      await tester.scrollUntilVisible(
        find.text(company),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      expect(inCard(company, find.text(label)), findsOneWidget);
      expect(inCard(company, find.text(day)), findsOneWidget);
    }
  });

  testWidgets('FEAT088 TC6 a chip shows its bonds only', (tester) async {
    await openPortfolio(tester, store);
    await tapOn(tester, find.text('Maturing / Matured 2'));
    expect(find.text('Showing 2 of 5'), findsOneWidget);
    expect(find.text('Example Cement Limited'), findsOneWidget);
    expect(find.text('Example Housing Limited'), findsNothing);
  });

  testWidgets('FEAT088 TC55 8 between the rows of chips, also large', (
    tester,
  ) async {
    for (final letters in [1.0, 2.0]) {
      await openPortfolio(tester, store, letters: letters);
      Rect chip(String text) => tester.getRect(
        find.ancestor(of: find.text(text), matching: find.byType(FilterChoice)),
      );
      final below = chip('Maturing / Matured 2');
      expect(below.top - chip('On-going 1').bottom, 8, reason: '$letters');
    }
  });

  testWidgets('FEAT088 TC8 the search of this page, and nothing found', (
    tester,
  ) async {
    await openPortfolio(tester, store);
    await tapOn(tester, find.byTooltip('Search this page'));
    await tester.enterText(find.byType(TextField), 'goldenpi');
    await tester.pumpAndSettle();
    expect(find.text('Showing 2 of 5'), findsOneWidget);
    await tester.enterText(find.byType(TextField), 'zzz');
    await tester.pumpAndSettle();
    expect(find.text('No bond found for “zzz”'), findsOneWidget);
    expect(
      find.text('Check the spelling, or search by ISIN, broker or goal.'),
      findsOneWidget,
    );
    await tapOn(tester, find.text('Show all bonds'));
    expect(find.text('Showing 5 of 5'), findsOneWidget);
    expect(find.byType(TextField), findsNothing);
  });

  testWidgets('FEAT088 TC9 the filter window', (tester) async {
    await openPortfolio(tester, store);
    await tapOn(tester, find.byTooltip('Filter'));
    expect(find.text('You can choose more than one.'), findsOneWidget);
    await tapOn(tester, find.text('Danger 2').last);
    await tapOn(tester, find.text('To enter 1'));
    expect(find.text('✓ Danger 2'), findsOneWidget);
    await tapOn(tester, find.text('Show 1 of 5 bonds'));
    expect(find.text('Showing 1 of 5'), findsOneWidget);
    await tapOn(tester, find.text('To enter ✕'));
    expect(find.text('Showing 2 of 5'), findsOneWidget);
    await tapOn(tester, find.text('Clear all'));
    expect(find.text('Showing 5 of 5'), findsOneWidget);
  });

  testWidgets('FEAT088 TC11 search and filter stay on Payout Details', (
    tester,
  ) async {
    await openPortfolio(tester, store);
    await tapOn(tester, find.byTooltip('Search this page'));
    await tester.enterText(find.byType(TextField), 'roads');
    await openPayouts(tester);
    expect(find.text('Showing 1 of 5'), findsOneWidget);
    expect(find.text('Example Housing Limited'), findsNothing);
  });

  testWidgets('FEAT088 TC11 Sort comes later', (tester) async {
    await openPortfolio(tester, store);
    await tapOn(tester, find.byTooltip('Sort'));
    expect(find.text('Sort: coming soon'), findsOneWidget);
    await tester.pump(const Duration(seconds: 4));
  });

  testWidgets('FEAT088 TC45 FEAT085 no bond yet', (tester) async {
    await openPortfolio(tester, FakePortfolio([]));
    expect(find.text('Holdings 0'), findsOneWidget);
    expect(find.text('All Holdings 0'), findsOneWidget);
    expect(find.text('No holdings in your portfolio yet'), findsOneWidget);
    await tapOn(tester, find.text('+ Add first bond'));
    await tapOn(tester, find.text('Go to Watchlist'));
    expect(asked, ['add', 'watchlist']);
    await openPayouts(tester);
    expect(find.text('No holdings in your portfolio yet'), findsOneWidget);
    expect(find.text('+ Add first bond'), findsNothing);
  });

  testWidgets('FEAT088 TC45 FEAT085 loading shows no numbers', (tester) async {
    final handle = tester.ensureSemantics();
    store.wait = Completer();
    await openPortfolio(tester, store, settle: false);
    expect(find.text('Holdings'), findsOneWidget);
    expect(find.bySemanticsLabel('Loading'), findsOneWidget);
    expect(find.textContaining('Showing'), findsNothing);
    store.wait!.complete();
    await tester.pumpAndSettle();
    expect(find.text('Holdings 5'), findsOneWidget);
    handle.dispose();
  });

  testWidgets('FEAT088 TC45 FEAT085 an error, and Try again', (tester) async {
    store.broken = true;
    await openPortfolio(tester, store);
    expect(find.text('Could not load your portfolio'), findsOneWidget);
    expect(find.text('Your bonds are safe on this phone.'), findsOneWidget);
    expect(find.text('Holdings'), findsOneWidget);
    store.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('Holdings 5'), findsOneWidget);
  });

  testWidgets(
    'FEAT088 TC46 FEAT085 Dismiss hides the error, the tab brings it back',
    (tester) async {
      store.broken = true;
      await openPortfolio(tester, store);
      await tapOn(tester, find.text('Dismiss'));
      expect(find.text('Could not load your portfolio'), findsNothing);
      await openPayouts(tester);
      expect(find.text('Could not load your portfolio'), findsOneWidget);
    },
  );

  testWidgets('FEAT088 TC95 after Dismiss every page keeps Try again', (
    tester,
  ) async {
    store.broken = true;
    await openPortfolio(tester, store);
    await tapOn(tester, find.text('Dismiss'));
    expect(find.text('Try again'), findsOneWidget);
    await openPayouts(tester);
    await tapOn(tester, find.text('Dismiss'));
    store.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('Cashflow Matrix'), findsOneWidget);
    await tapOn(tester, find.textContaining('Holdings'));
    store.broken = true;
    await openBond(tester, 'Example Housing Limited');
    await tapOn(tester, find.text('Dismiss'));
    store.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('RETURNS OVERVIEW'), findsOneWidget);
  });

  testWidgets(
    'FEAT088 TC47 FEAT087 a failed Sync is told on top, the bonds stay',
    (tester) async {
      await openPortfolio(tester, store);
      state(tester)
          .read(frameProvider.notifier)
          .synced(SyncStatus.failed, since: const Duration(days: 2));
      await tester.pumpAndSettle();
      expect(find.text('Could not sync'), findsOneWidget);
      expect(
        find.text(
          'The source did not answer. You see the last known facts from '
          '28 Dec 2026.',
        ),
        findsOneWidget,
      );
      expect(find.text('Example Housing Limited'), findsOneWidget);
      await tapOn(tester, find.text('Try again'));
      expect(asked, ['sync']);
      await tapOn(tester, find.text('Dismiss'));
      expect(find.text('Could not sync'), findsNothing);
    },
  );

  testWidgets(
    'FEAT088 TC51 FEAT092 the copy signs copy, and do not open the bond',
    (tester) async {
      final copies = watchCopies(tester);
      await openPortfolio(tester, store);
      await tapOn(tester, find.byTooltip('Copy company name and ISIN').first);
      expect(find.text('Company name and ISIN copied'), findsOneWidget);
      await tapOn(tester, find.byTooltip('Copy ISIN').first);
      expect(find.text('ISIN copied'), findsOneWidget);
      expect(copies, ['Example Housing Limited INE000S07086', 'INE000S07086']);
      expect(find.text('Holdings 5'), findsOneWidget);
      await tester.pump(const Duration(seconds: 4));
    },
  );

  testWidgets('FEAT088 TC54 FEAT117 hidden amounts show dots', (tester) async {
    await openPortfolio(tester, store, hidden: true);
    expect(find.text('₹\u00a0••••'), findsNWidgets(3));
    expect(find.textContaining('1,00,000'), findsNothing);
  });

  testWidgets(
    'FEAT088 TC49 FEAT093 a card opens its bond, Back keeps the place',
    (tester) async {
      await openPortfolio(tester, store);
      final list = find.byType(Scrollable).first;
      await tester.drag(list, const Offset(0, -300));
      await tester.pumpAndSettle();
      final was = tester.state<ScrollableState>(list).position.pixels;
      expect(was, greaterThan(100));
      await tester.tap(find.text('Example Roads Limited'));
      await tester.pumpAndSettle();
      expect(find.text('RETURNS OVERVIEW'), findsOneWidget);
      await tester.binding.handlePopRoute();
      await tester.pumpAndSettle();
      expect(find.text('Holdings 5'), findsOneWidget);
      expect(
        tester
            .state<ScrollableState>(find.byType(Scrollable).first)
            .position
            .pixels,
        was,
      );
    },
  );

  testWidgets(
    'FEAT088 TC5 FEAT085 the menu and the round button ask the place',
    (tester) async {
      await openPortfolio(tester, store);
      final box = state(tester);
      PortfolioPlace place() => box.read(portfolioPlaceProvider);
      expect(place().hasAdd, isTrue);
      await openPayouts(tester);
      expect(place().hasAdd, isFalse);
      await openBond(tester, 'Example Housing Limited');
      expect(place().hasAdd, isFalse);
      box.read(portfolioPlaceProvider.notifier).toStart();
      await tester.pumpAndSettle();
      expect(find.text('Showing 5 of 5'), findsOneWidget);
      expect(place().hasAdd, isTrue);
    },
  );
}
