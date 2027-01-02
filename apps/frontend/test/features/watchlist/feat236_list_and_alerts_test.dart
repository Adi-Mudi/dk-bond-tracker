// The first page asks for the bonds and for the alerts at once, not one after
// the other (FEAT-236 XC-10, AF-09).
import 'dart:async';

import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_bond_row.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat022_card_line_test.dart' show tall;
import 'feat022_ledger_test.dart' show fourBonds, openLedger;
import 'watchlist_fake.dart';

/// Each of the two questions ends when the test says so.
class _Slow extends FakeWatchlist {
  final asked = <String>[];
  final bondsEnd = Completer<void>(), alertsEnd = Completer<void>();

  @override
  Future<LedgerPage> bonds({
    String? after,
    BondTier? group,
    LedgerSort? sort,
  }) async {
    asked.add('bonds');
    await bondsEnd.future;
    return super.bonds(after: after, group: group, sort: sort);
  }

  @override
  Future<List<RatingAlert>> alerts() async {
    asked.add('alerts');
    await alertsEnd.future;
    return super.alerts();
  }
}

void main() {
  for (final (first, last) in [('bonds', 'alerts'), ('alerts', 'bonds')]) {
    testWidgets('FEAT236 XC10 TC64 both questions are asked at once; $first '
        'answer first, $last last', (tester) async {
      tall(tester);
      final bonds = _Slow()..pages = fourBonds().pages;
      await openLedger(tester, bonds);
      expect(bonds.asked, unorderedEquals(['bonds', 'alerts']));
      final ends = {'bonds': bonds.bondsEnd, 'alerts': bonds.alertsEnd};
      ends[first]!.complete();
      await tester.pump();
      expect(
        find.byType(BondRow),
        findsNothing,
        reason: 'one page, one change',
      );
      ends[last]!.complete();
      await tester.pumpAndSettle();
      expect(find.byType(BondRow), findsNWidgets(4));
    });
  }

  for (final which in ['bonds', 'alerts', 'both']) {
    testWidgets('FEAT236 XC10 TC65 a fault of $which is the one known fault '
        'of the list', (tester) async {
      tall(tester);
      final bonds = _Slow()..pages = fourBonds().pages;
      await openLedger(tester, bonds);
      if (which != 'alerts') {
        bonds.bondsEnd.completeError(const WatchlistFault());
      }
      if (which != 'bonds') {
        bonds.alertsEnd.completeError(const WatchlistFault());
      }
      await tester.pump();
      if (which == 'alerts') bonds.bondsEnd.complete();
      if (which == 'bonds') bonds.alertsEnd.complete();
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.byType(BondRow), findsNothing);
      expect(find.text('Try again'), findsOneWidget);
    });
  }
}
