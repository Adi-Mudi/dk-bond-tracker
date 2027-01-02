// traces: FEAT-033
// A bond of a company that is bought already: the refusal of the engine, from
// its answer to the two pages that show it.
import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/data/repositories/move_store.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat018_target_fields_test.dart' show quantity, type, typed;
import 'feat022_watchlist_store_test.dart' show refused, reply;
import 'feat242_own_values_test.dart' show tapOn;
import 'feat243_wait_test.dart' show save;
import 'move_host.dart' as host;
import 'watchlist_fake.dart';

const rule =
    'You already own a bond of this company. '
    'Your core rule: one company, one bond.';
const company = 'Example Finance Limited';
const isin = 'INE000X01234';
const keptValues = 'Your typed values are still here. Nothing was cleared.';

/// What the engine answers.
FakeEngine engineWith(Map<String, Object?> bought) => FakeEngine(
  (_) async =>
      reply(refused('companyBought', {'bondId': 'b9', ...bought}), status: 409),
);

/// The text in a blue box of its own.
Finder blueBox(String text) => find.ancestor(
  of: find.text(text),
  matching: find.byWidgetPredicate(
    (one) =>
        one is Container &&
        one.decoration is BoxDecoration &&
        (one.decoration! as BoxDecoration).color == AppColor.isinSoft,
  ),
);

double topOf(WidgetTester tester, Finder what) => tester.getRect(what).top;

void main() {
  Future<void> refuseSave(
    WidgetTester tester,
    Map<String, Object?> bought,
  ) async {
    final list = FakeWatchlist();
    final refusal = await tester.runAsync(
      () => WatchlistStore(engineWith(bought).api(), pause: (_) async {}).save(
        isin: found,
        own: OwnValues.none,
        input: const OwnerInput(),
        confirmed: null,
        key: 'one-key-of-this-save',
      ),
    );
    list.outcomes = [refusal!];
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(found))),
      watchlist: list,
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await type(tester, quantity, '200');
    await tapOn(tester, save);
  }

  testWidgets('FEAT033 TC68 the Add form names the bought bond', (
    tester,
  ) async {
    await refuseSave(tester, {'company': company, 'isin': isin});
    expect(find.text(rule), findsOneWidget);
    expect(blueBox(company), findsOneWidget);
    expect(blueBox(isin), findsOneWidget);
    expect(
      topOf(tester, blueBox(company)),
      greaterThan(topOf(tester, find.text(rule))),
    );
    expect(
      topOf(tester, blueBox(isin)),
      greaterThan(topOf(tester, blueBox(company))),
    );
    expect(topOf(tester, save), greaterThan(topOf(tester, blueBox(isin))));
    expect(typed(tester, quantity), '200');
  });

  testWidgets('FEAT033 TC68 a bought bond without a name shows its ISIN', (
    tester,
  ) async {
    await refuseSave(tester, {'company': null, 'isin': isin});
    expect(find.text(rule), findsOneWidget);
    expect(blueBox(isin), findsOneWidget);
  });

  for (final width in [412.0, 320.0]) {
    testWidgets(
      'FEAT033 TC68 a refused move names the bought bond, $width dp',
      (tester) async {
        final moves = host.FakeMoves();
        final refusal = await tester.runAsync(
          () =>
              MoveStore(engineWith({'company': company, 'isin': isin}).api())
                  .move(
                    'grip',
                    BondMove(
                      quantity: 100,
                      investedMinor: 10000000,
                      boughtOn: host.tenth,
                      brokerRef: 'Grip',
                    ),
                    key: 'one-key-of-this-move',
                  ),
        );
        moves.outcomes = [refusal!];
        await host.openMove(
          tester,
          moves,
          width: width,
          letters: width == 320 ? 2 : 1,
        );
        await host.fill(tester, on: DateTime.utc(2026, 12, 20));
        await host.tapMove(tester);
        await tester.tap(host.moveButton.last);
        await tester.pumpAndSettle();
        expect(find.text('Could not move the bond'), findsOneWidget);
        expect(find.text(rule), findsOneWidget);
        expect(find.text(keptValues), findsOneWidget);
        // The card on top of the form names the bond that is moved.
        final name = blueBox(company).last;
        final number = blueBox(isin).last;
        expect(
          topOf(tester, name),
          greaterThan(topOf(tester, find.text(rule))),
        );
        expect(topOf(tester, number), greaterThan(topOf(tester, name)));
        expect(
          topOf(tester, find.text(keptValues)),
          greaterThan(topOf(tester, number)),
        );
        for (final (box, value) in [
          ('Purchased Quantity', '100'),
          ('Invested Amount', '1,00,000'),
          ('Demat / Broker Ref', 'Grip'),
        ]) {
          expect(
            tester.widget<TextField>(host.box(box)).controller!.text,
            value,
          );
        }
        expect(find.text('20 Dec 2026'), findsOneWidget);
      },
    );
  }
}
