// FEAT-242 XC-20: the layout lock.
import 'dart:convert';
import 'dart:io';

import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_card_line_test.dart' show tall;
import 'feat047_changes_test.dart' show SyncedWatchlist;
import 'feat242_form_cards_test.dart' show openEdit, openFound;
import 'feat242_own_values_test.dart' show tapOn;
import 'feat242_shared_card_test.dart'
    show openDetails, openForm, openList, twoBonds;
import 'watchlist_fake.dart';

/// The places the Developer approved. Only their yes changes this file:
/// guard G-016 stops every other commit.
final _approved = File('test/features/watchlist/feat242_approved_layout.json');

/// `flutter test --dart-define=RECORD_LAYOUT=true` writes the places of now.
const _record = bool.fromEnvironment('RECORD_LAYOUT');

final Map<String, Future<void> Function(WidgetTester)> _pages = {
  'ledger': (tester) => openList(tester, twoBonds()),
  'add form, empty': openForm,
  'add form, found': openFound,
  'add form, red boxes': (tester) async {
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(found))),
      watchlist: FakeWatchlist()
        ..outcomes = [
          const DetailsMissing({NeededBox.expectedYield, NeededBox.secured}),
        ],
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await tapOn(tester, find.text('Save to Watchlist'));
    expect(find.text('Needed'), findsNWidgets(2));
  },
  'details': openDetails,
  'ledger, after Sync': (tester) => openList(tester, SyncedWatchlist()),
  'details, after Sync': (tester) async {
    await openList(tester, SyncedWatchlist());
    await tapOn(tester, firstRow);
  },
  'edit target': openEdit,
};

const _phones = [(411.0, 1.15), (360.0, 1.0)];

final _digits = RegExp('[0-9]+');
final _oneOrMore = RegExp(r'\b(month|day|payment)s\b');

String? _nameOf(Widget part) => switch (part) {
  AppCard() => '== card',
  // The name at the top moves by itself: its letters are no layout.
  Text(:final data) when data == 'DK' || data?.length == 1 => null,
  Text(:final data, :final textSpan) =>
    data ?? textSpan?.toPlainText(includePlaceholders: false),
  TextField(:final decoration) => 'input ${decoration?.hintText ?? ''}',
  IconButton(:final tooltip) => 'icon $tooltip',
  _ => null,
};

/// From top to bottom and from left to right: what stands there, where it
/// begins and how wide it is. Numbers move with the day, so a text that has
/// one is told without its place.
List<String> placesOf(WidgetTester tester) {
  final seen = <(double, double, int, String)>[];
  final parts = find.byWidgetPredicate((part) => _nameOf(part) != null);
  for (final (at, one) in parts.evaluate().indexed) {
    final box = one.renderObject;
    if (box is! RenderBox || !box.hasSize || box.size.isEmpty) continue;
    final name = _nameOf(one.widget)!.replaceAll('\n', ' ');
    final place = box.localToGlobal(Offset.zero);
    final said = name
        .replaceAll(_digits, '#')
        .replaceAllMapped(_oneOrMore, (word) => word[1]!);
    final where = one.widget is Text && _digits.hasMatch(name)
        ? ''
        : ' | left ${place.dx.round()} | width ${box.size.width.round()}';
    seen.add((place.dy.roundToDouble(), place.dx, at, '$said$where'));
  }
  seen.sort((a, b) {
    final down = a.$1.compareTo(b.$1);
    if (down != 0) return down;
    final right = a.$2.compareTo(b.$2);
    return right != 0 ? right : a.$3.compareTo(b.$3);
  });
  return [for (final one in seen) one.$4];
}

String difference(List<String> approved, List<String> now) {
  final gone = [...approved];
  final added = [
    for (final one in now)
      if (!gone.remove(one)) one,
  ];
  if (gone.isEmpty && added.isEmpty) return 'the order changed';
  return [
    for (final one in gone) '  approved: $one',
    for (final one in added) '  now:      $one',
  ].join('\n');
}

void main() {
  setUpAll(loadFonts);
  final approved = _record
      ? <String, dynamic>{}
      : jsonDecode(_approved.readAsStringSync()) as Map<String, dynamic>;
  final now = <String, List<String>>{};

  for (final (width, letters) in _phones) {
    for (final MapEntry(key: page, value: open) in _pages.entries) {
      final name = '$page, $width dp, letters $letters';
      testWidgets('FEAT242 XC20 TC84 layout lock: $name', (tester) async {
        tall(tester, width: width);
        tester.platformDispatcher.textScaleFactorTestValue = letters;
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        await open(tester);
        final places = placesOf(tester);
        expect(places.length, greaterThan(10));
        now[name] = places;
        if (_record) return;
        final wanted = (approved[name] as List).cast<String>();
        if (jsonEncode(places) == jsonEncode(wanted)) return;
        fail(
          'THE LAYOUT CHANGED on "$name".\n${difference(wanted, places)}\n'
          'Put it back, or ask the Developer in one plain sentence: '
          '"This moves X from A to B".',
        );
      });
    }
  }

  test('FEAT242 XC20 TC85 a moved box and another order are found', () {
    const before = ['Coupon | left 30 | width 160', 'Save | left 30 | width 9'];
    expect(
      difference(before, ['Coupon | left 30 | width 340', before.last]),
      '  approved: Coupon | left 30 | width 160\n'
      '  now:      Coupon | left 30 | width 340',
    );
    expect(difference(before, before.reversed.toList()), 'the order changed');
  });

  tearDownAll(() {
    if (!_record) return;
    _approved.writeAsStringSync(
      '${const JsonEncoder.withIndent(' ').convert(now)}\n',
    );
  });
}
