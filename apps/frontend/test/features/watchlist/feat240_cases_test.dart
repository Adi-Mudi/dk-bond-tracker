@Tags(['feat240'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show box, colorOf, inBox, show;
import 'feat240_rating_test.dart'
    show Json, boxes, careLowered, history, rated, shownRating, signal;
import 'feat240_security_test.dart' show charge, cover, more, noAssets;

const howSecured = 'How is it secured?';
const ended = '2024-03-14';

List<MessageTone> tones(WidgetTester tester) => [
  for (final (tone, _) in boxes(tester)) tone,
];

/// The texts inside the open window, from top to bottom.
List<String> window(WidgetTester tester) => [
  for (final text
      in find
          .descendant(of: find.byType(AlertDialog), matching: find.byType(Text))
          .evaluate())
    (text.widget as Text).data ?? '',
];

Future<void> tapMore(WidgetTester tester, [Finder? which]) async {
  await tester.ensureVisible(which ?? more);
  await tester.pumpAndSettle();
  await tester.tap(which ?? more);
  await tester.pumpAndSettle();
}

/// The form with [facts] on 26 December 2026.
Future<void> showLate(WidgetTester tester, Json facts) async {
  await openAddForm(
    tester,
    FakeEngine((_) async => ok({...answer(found), ...facts})),
    now: () => DateTime.utc(2026, 12, 26),
  );
  await fetchIsin(tester, found);
  await tester.pumpAndSettle();
}

/// 320 dp wide with letters at 200 percent.
void smallAndLarge(WidgetTester tester) {
  tester.view.physicalSize = const Size(320, 700);
  tester.view.devicePixelRatio = 1;
  tester.platformDispatcher.textScaleFactorTestValue = 2;
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
}

final Json fiveBoxes = {
  ...shownRating('AA-(CE)', 'care'),
  'agenciesDiffer': true,
  'agencyRatings': [
    rated('care', 'AA-(CE)', '2026-10-09'),
    rated('crisil', 'AA+', '2025-06-01'),
  ],
  'ratingSignals': [
    careLowered,
    signal('crisil', 'raised', from: 'AA', to: 'AA+', on: '2025-06-01'),
  ],
  'negativeWatches': [
    {'agency': 'care', 'agencyName': null},
  ],
  'ratingHistory': [
    history('care', [('AA-(CE)', '2026-10-09', 'lowered')]),
  ],
};

double contrast(Color a, Color b) {
  final (x, y) = (a.computeLuminance() + 0.05, b.computeLuminance() + 0.05);
  return x > y ? x / y : y / x;
}

void main() {
  setUpAll(loadFonts);

  testWidgets('FEAT240 XC14 TC44 ended and unsecured, cannot be closed', (
    tester,
  ) async {
    await showLate(tester, {'maturityDate': ended, 'secured': false});
    expect(find.text('2 risk signs: Already ended, Unsecured'), findsOne);
    expect(boxes(tester), hasLength(2));
    expect(boxes(tester).first.$2, [
      'This bond already ended on 14 Mar 2024. You cannot buy it any more.',
    ]);
    expect(
      find.descendant(
        of: find.byType(MessageBox),
        matching: find.byWidgetPredicate(
          (one) => one is ButtonStyleButton || one is IconButton,
        ),
      ),
      findsNothing,
    );
  });

  test(
    'FEAT240 XC14 TC45 yesterday, today and tomorrow by the day in India',
    () {
      bool endedAt(DateTime end, DateTime now) =>
          hasEnded(BondFacts(isin: found, maturityDate: end), indiaDay(now));
      final before = DateTime.utc(2026, 12, 26, 18, 29, 59);
      final after = DateTime.utc(2026, 12, 26, 18, 30);
      expect(endedAt(DateTime.utc(2026, 12, 25), before), isTrue);
      expect(endedAt(DateTime.utc(2026, 12, 26), before), isFalse);
      expect(endedAt(DateTime.utc(2026, 12, 27), before), isFalse);
      expect(endedAt(DateTime.utc(2026, 12, 26), after), isTrue);
      expect(endedAt(DateTime.utc(2026, 12, 27), after), isFalse);
      expect(indiaDay(after.toLocal()), indiaDay(after));
    },
  );

  testWidgets('FEAT240 XC14 TC46 no end date, no date, a government bond', (
    tester,
  ) async {
    await showLate(tester, {'maturityDate': null});
    expect(find.textContaining('risk sign'), findsNothing);
    expect(boxes(tester), isEmpty);
    await showLate(tester, {'maturityDate': null, 'noEndDate': true});
    expect(colorOf(tester, '1 risk sign: No end date'), AppColor.error);
    expect(tones(tester), [MessageTone.danger]);
    await showLate(tester, {'issuerType': 'government', 'maturityDate': ended});
    expect(find.text('1 risk sign: Already ended'), findsOne);
    expect(
      find.textContaining('already ended on 14 Mar 2024'),
      findsNWidgets(2),
    );
  });

  testWidgets('FEAT240 XC15 TC49 row 13 an ended bond keeps its cover', (
    tester,
  ) async {
    await showLate(tester, {
      ...cover(110, text: charge),
      'maturityDate': ended,
      'payoutCycle': 'atMaturity',
    });
    expect(inBox('Security', '110% covered'), findsOne);
    expect(find.text('Assets cover 110% of principal.'), findsOne);
    expect(more, findsOne);
    expect(find.text('2 risk signs: Already ended, At maturity'), findsOne);
  });

  testWidgets('FEAT240 XC15 TC50 row 9 nobody knows if it is secured', (
    tester,
  ) async {
    await show(tester, {});
    expect(inBox('Security', 'Choose'), findsOne);
    expect(find.textContaining('over not known'), findsNothing);
    expect(find.text('Asset details not known.'), findsNothing);
    expect(more, findsNothing);
  });

  testWidgets('FEAT240 XC15 TC52 133.3333 percent is rounded down', (
    tester,
  ) async {
    await show(tester, cover(133.3333, text: charge));
    expect(inBox('Security', '133.33% covered'), findsOne);
    expect(find.text('Assets cover 133.33% of principal.'), findsOne);
  });

  testWidgets('FEAT240 XC16 TC53 three ways to close, no website is asked', (
    tester,
  ) async {
    final engine = FakeEngine(
      (_) async => ok({...answer(found), ...cover(110, text: charge)}),
    );
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    final calls = engine.seen.length;
    for (final close in <Future<void> Function()>[
      () => tester.tap(find.text('Close')),
      () async => tester.binding.handlePopRoute(),
      () => tester.tapAt(const Offset(4, 4)),
    ]) {
      await tapMore(tester);
      expect(find.text(howSecured), findsOne);
      await close();
      await tester.pumpAndSettle();
      expect(find.text(howSecured), findsNothing);
      expect(inBox('Security', '110% covered'), findsOne);
    }
    expect(engine.seen, hasLength(calls));
  });

  testWidgets('FEAT240 XC16 TC54 the last word of a long text can be read', (
    tester,
  ) async {
    smallAndLarge(tester);
    await show(tester, cover(110, text: '${'charge ' * 142}end'));
    await tapMore(tester);
    final view = find.descendant(
      of: find.byType(AlertDialog),
      matching: find.byType(SingleChildScrollView),
    );
    await tester.drag(view, const Offset(0, -20000));
    await tester.pumpAndSettle();
    final text = find.textContaining('Text of the website:');
    expect(
      tester.getBottomLeft(text).dy,
      lessThanOrEqualTo(tester.getBottomLeft(view).dy + 1),
    );
    expect(find.text(howSecured).hitTestable(), findsOne);
    expect(find.text('Close').hitTestable(), findsOne);
  });

  testWidgets('FEAT240 XC16 TC55 a web address is plain text', (tester) async {
    const text = 'See https://example.com/a and <a href>here</a>';
    await show(tester, cover(110, text: text));
    await tapMore(tester);
    final shown = tester.widget<Text>(find.textContaining(text));
    shown.textSpan?.visitChildren((span) {
      expect(span is TextSpan ? span.recognizer : null, isNull);
      return true;
    });
    await tester.tap(find.textContaining(text));
    await tester.pumpAndSettle();
    expect(find.text(howSecured), findsOne);
  });

  testWidgets('FEAT240 XC18 TC61 the words and the targets of Security', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await show(tester, cover(110, text: charge));
    expect(
      find.bySemanticsLabel(RegExp(r'Security\s+Secured\s+110% covered')),
      findsOne,
    );
    expect(find.bySemanticsLabel('More. How is it secured?'), findsOne);
    final size = tester.getSize(more);
    expect(size.height, greaterThanOrEqualTo(48));
    expect(size.width, greaterThanOrEqualTo(48));
    await tapMore(tester);
    final close = tester.getSize(find.widgetWithText(FilledButton, 'Close'));
    expect(close.height, greaterThanOrEqualTo(48));
    handle.dispose();
  });

  testWidgets('FEAT240 XC18 TC69 the tag goes under the word', (tester) async {
    smallAndLarge(tester);
    for (final (percent, tag) in [
      (null, 'Cover not known'),
      (99.99, '99.99% covered'),
    ]) {
      await show(tester, cover(percent, text: charge));
      expect(tester.takeException(), isNull);
      final word = tester.getRect(inBox('Security', 'Secured'));
      final seen = tester.getRect(find.text(tag));
      expect(seen.top, greaterThanOrEqualTo(word.bottom));
      expect(seen.right, lessThan(tester.getRect(box('Security')).right));
    }
  });

  testWidgets('FEAT240 XC19 TC63 the words of a tag have contrast', (
    tester,
  ) async {
    for (final (color, back) in [
      (AppColor.success, AppColor.successSoft),
      (AppColor.warning, AppColor.warningSoft),
      (AppColor.error, AppColor.errorSoft),
      (AppColor.accent, AppColor.accentSoft),
    ]) {
      expect(contrast(color, back), greaterThanOrEqualTo(4.5));
    }
    for (final (percent, color) in [
      (110, AppColor.success),
      (80, AppColor.warning),
      (60, AppColor.error),
    ]) {
      await show(tester, cover(percent, covers: 'principalAndInterest'));
      expect(colorOf(tester, '$percent% covered'), color);
    }
  });

  testWidgets('FEAT240 XC20 TC66 a low cover and Unrated, each once', (
    tester,
  ) async {
    await show(tester, {...cover(60), 'unrated': true});
    expect(find.text('2 risk signs: Unrated, Low asset cover'), findsOne);
  });

  testWidgets('FEAT240 XC20 TC67 80, 110 and not known give no sign', (
    tester,
  ) async {
    for (final facts in <Json>[
      cover(80),
      cover(110),
      cover(null, text: charge),
      {'secured': true},
    ]) {
      await show(tester, facts);
      expect(find.textContaining('risk sign'), findsNothing);
    }
  });

  test('FEAT240 XC20 TC68 the sign starts below 75 percent', () {
    for (final (percent, sign) in [
      (74.99, RiskSign.lowCover),
      (74.9999, RiskSign.lowCover),
      (75.0, null),
    ]) {
      final facts = BondFacts(
        isin: found,
        secured: true,
        assetCover: AssetCover(percent: percent),
      );
      expect(securityRisk(facts), sign, reason: '$percent');
    }
  });

  testWidgets('FEAT240 AC1 TC70 row m a low cover is a red sign', (
    tester,
  ) async {
    await show(tester, cover(60));
    expect(colorOf(tester, '1 risk sign: Low asset cover'), AppColor.error);
    expect(find.text(noAssets), findsNothing);
  });

  for (final (row, signals, lines) in [
    (
      'row 3',
      [
        signal(
          'care',
          'lowered',
          from: 'AA+',
          to: 'AA',
          on: '2026-10-09',
          first: 'AA',
          firstOn: '2019-10-05',
        ),
      ],
      [
        'Danger: CARE lowered it',
        'AA+ to AA in Oct 2026',
        'First rating: AA in Oct 2019',
      ],
    ),
    (
      'row 6',
      [careLowered],
      [
        'Danger: CARE lowered it',
        'AA to AA- in Oct 2026',
        'First rating: AA in Oct 2019',
      ],
    ),
  ]) {
    testWidgets('FEAT240 XC21 TC71 $row is red and counted once', (
      tester,
    ) async {
      final to = '${signals.single['to']}';
      await show(tester, {
        ...shownRating(to, 'care'),
        'ratingSignals': signals,
      });
      expect(boxes(tester).single.$1, MessageTone.danger);
      expect(boxes(tester).single.$2, lines);
      expect(colorOf(tester, to), AppColor.error);
      expect(colorOf(tester, 'CARE'), AppColor.error);
      expect(find.text('1 risk sign: Rating lowered'), findsOne);
    });
  }

  testWidgets('FEAT240 XC21 TC72 raised, never changed, and withdrawn', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA+', 'care'),
      'ratingSignals': [
        signal('care', 'raised', from: 'AA', to: 'AA+', on: '2026-01-10'),
      ],
    });
    expect(tones(tester), [MessageTone.good]);
    expect(find.textContaining('risk sign'), findsNothing);
    await show(tester, shownRating('AA', 'care'));
    expect(boxes(tester), isEmpty);
    expect(find.textContaining('risk sign'), findsNothing);
    await show(tester, {
      'ratingSignals': [careLowered],
    });
    expect(tones(tester), [MessageTone.danger]);
    expect(find.text('1 risk sign: Rating lowered'), findsOne);
    for (final label in ['Rating', 'Rating Agency']) {
      final value = tester.widget<Text>(inBox(label, 'Not known'));
      expect(value.style?.color, isNot(AppColor.error));
    }
  });

  testWidgets('FEAT240 XC21 TC73 an old lowering names its month', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'crisil'),
      'ratingSignals': [
        signal('care', 'lowered', from: 'AA', to: 'A', on: '2018-09-05'),
      ],
    });
    expect(boxes(tester).single.$2, [
      'Danger: CARE lowered it',
      'AA to A in Sep 2018',
    ]);
  });

  testWidgets('FEAT240 XC22 TC74 one, two and three agencies watch', (
    tester,
  ) async {
    const names = ['care', 'icra', 'crisil'];
    for (var count = 1; count <= 3; count++) {
      await show(tester, {
        ...shownRating('AA', 'care'),
        'negativeWatches': [
          for (final agency in names.take(count))
            {'agency': agency, 'agencyName': null},
        ],
      });
      expect(tones(tester), [MessageTone.caution]);
      expect(boxes(tester).single.$2, [
        for (final agency in names.take(count))
          '${agency.toUpperCase()} watches this rating, it may be lowered',
      ]);
      expect(colorOf(tester, 'AA'), isNot(AppColor.error));
      expect(find.textContaining('Danger'), findsNothing);
      expect(find.textContaining('risk sign'), findsNothing);
    }
  });

  testWidgets('FEAT240 XC23 TC77 five and six agencies, three rows', (
    tester,
  ) async {
    const all = ['care', 'icra', 'crisil', 'acuite', 'indiaRatings', 'other'];
    for (final (count, last) in [
      (5, 'and 2 more agencies'),
      (6, 'and 3 more agencies'),
    ]) {
      await show(tester, {
        ...shownRating('AA', 'care'),
        'agenciesDiffer': true,
        'agencyRatings': [
          for (final agency in all.take(count))
            rated(agency, agency == 'care' ? 'AA' : 'AA+', '2026-03-02'),
        ],
      });
      final (tone, lines) = boxes(tester).single;
      expect(tone, MessageTone.caution);
      expect(lines, hasLength(1 + 3 * 4 + 1));
      expect(lines.last, last);
    }
  });

  testWidgets('FEAT240 XC23 TC78 one agency has no box, AA and AA(CE) agree', (
    tester,
  ) async {
    await show(tester, shownRating('AA', 'care'));
    expect(boxes(tester), isEmpty);
    await show(tester, {
      ...shownRating('AA', 'care'),
      'agencyRatings': [
        rated('care', 'AA', '2026-03-02'),
        rated('icra', 'AA(CE)', '2026-02-02'),
      ],
    });
    expect(tones(tester), [MessageTone.plain]);
    expect(boxes(tester).single.$2.first, 'All ratings');
    expect(boxes(tester).single.$2, contains('AA(CE)'));
  });

  testWidgets('FEAT240 XC24 TC80 the words of the green box', (tester) async {
    await show(tester, {
      ...shownRating('AA', 'care'),
      'ratingSignals': [
        signal(
          'crisil',
          'raised',
          from: 'AA',
          to: 'AA+',
          on: '2025-06-01',
          first: 'AA',
          firstOn: '2019-10-05',
        ),
      ],
    });
    expect(boxes(tester).single.$2, [
      'CRISIL raised it',
      'AA to AA+ in Jun 2025',
      'First rating: AA in Oct 2019',
    ]);
  });

  testWidgets('FEAT240 XC24 TC81 a kind without content leaves no gap', (
    tester,
  ) async {
    await show(tester, shownRating('AA', 'care'));
    final empty = tester.getTopLeft(find.text('B. FINANCIAL ECONOMICS')).dy;
    await show(tester, {
      ...shownRating('AA', 'care'),
      'negativeWatches': [
        {'agency': 'care', 'agencyName': null},
      ],
    });
    final one = tester.getSize(find.byType(MessageBox)).height;
    final after = tester.getTopLeft(find.text('B. FINANCIAL ECONOMICS')).dy;
    expect(after - empty, closeTo(one, 12));
  });

  testWidgets('FEAT240 XC24 TC82 a raise of 2015 is still green', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'care'),
      'ratingSignals': [
        signal('care', 'raised', from: 'A', to: 'AA', on: '2015-02-01'),
      ],
    });
    expect(tones(tester), [MessageTone.good]);
    expect(find.text('A to AA in Feb 2015'), findsOne);
  });

  testWidgets('FEAT240 XC26 TC86 the messages are read in their order', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await show(tester, fiveBoxes);
    final read = [
      for (final node in tester.semantics.simulatedAccessibilityTraversal())
        node.label,
    ];
    int at(String start) => read.indexWhere((one) => one.startsWith(start));
    final order = [
      at('Danger: CARE lowered it. AA to AA minus in October 2026'),
      at('CARE watches this rating'),
      at('Agencies differ. CARE, AA minus C E, October 2026'),
      at('CRISIL raised it. AA to AA plus in June 2025'),
      at('Extra support C E'),
      at('Rating history'),
      at('More about the rating history'),
    ];
    expect(order, everyElement(greaterThanOrEqualTo(0)), reason: '$read');
    expect(order, [...order]..sort());
    final size = tester.getSize(more);
    expect(size.height, greaterThanOrEqualTo(48));
    expect(size.width, greaterThanOrEqualTo(48));
    handle.dispose();
  });

  testWidgets('FEAT240 AC1 TC88 row o another agency lowered it', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('A+', 'icra'),
      'ratingSignals': [careLowered],
    });
    expect(tones(tester), [MessageTone.danger]);
    expect(find.text('1 risk sign: Rating lowered'), findsOne);
    expect(colorOf(tester, 'A+'), isNot(AppColor.error));
  });

  for (final (isFirst, word, change) in [
    (true, 'First rating', 'firstRating'),
    (false, 'First known', 'firstKnown'),
  ]) {
    testWidgets(
      'FEAT240 XC27 TC89 TC90 "$word" on the form and in the window',
      (tester) async {
        await show(tester, {
          ...shownRating('AA-', 'care'),
          'ratingSignals': [
            signal(
              'care',
              'lowered',
              from: 'AA',
              to: 'AA-',
              on: '2026-10-09',
              first: 'AA',
              firstOn: '2019-10-05',
              isFirst: isFirst,
            ),
          ],
          'ratingHistory': [
            history('care', [
              ('AA-', '2026-10-09', 'lowered'),
              ('AA', '2019-10-05', change),
            ]),
          ],
        });
        expect(find.text('$word: AA in Oct 2019'), findsOne);
        await tapMore(tester);
        expect(window(tester), contains(word));
      },
    );
  }

  testWidgets('FEAT240 XC28 TC92 Close and Back, no call goes out', (
    tester,
  ) async {
    final engine = FakeEngine(
      (_) async => ok({...answer(found), ...fiveBoxes}),
    );
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    final calls = engine.seen.length;
    for (final close in <Future<void> Function()>[
      () => tester.tap(find.text('Close')),
      () async => tester.binding.handlePopRoute(),
    ]) {
      await tapMore(tester);
      expect(window(tester).first, 'Rating history');
      await close();
      await tester.pumpAndSettle();
      expect(find.byType(AlertDialog), findsNothing);
      expect(boxes(tester), hasLength(5));
    }
    expect(engine.seen, hasLength(calls));
  });

  testWidgets('FEAT240 XC28 TC93 an agency that withdrew stands last', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'care'),
      'ratingHistory': [
        history('care', [('AA', '2019-10-05', 'firstRating')]),
        history('crisil', [
          (null, '2026-11-02', 'withdrawn'),
          ('AA', '2019-10-05', 'firstRating'),
        ]),
      ],
    });
    await tapMore(tester);
    expect(window(tester), [
      'Rating history',
      ...['CARE', 'AA', 'Oct 2019', 'First rating'],
      ...['CRISIL', '–', 'Nov 2026', 'Withdrawn'],
      ...['CRISIL', 'AA', 'Oct 2019', 'First rating'],
      'Close',
    ]);
  });

  testWidgets('FEAT240 XC28 TC94 100 changes scroll to the oldest', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'care'),
      'ratingHistory': [
        history('care', [
          for (var at = 0; at < 99; at++)
            ('AA', '2026-10-09', at.isEven ? 'raised' : 'lowered'),
          ('A', null, 'firstKnown'),
        ]),
      ],
    });
    await tapMore(tester);
    await tester.drag(
      find.descendant(
        of: find.byType(AlertDialog),
        matching: find.byType(SingleChildScrollView),
      ),
      const Offset(0, -20000),
    );
    await tester.pumpAndSettle();
    expect(find.text('Date not known').hitTestable(), findsOne);
    expect(find.text('First known').hitTestable(), findsOne);
    expect(find.text('Close').hitTestable(), findsOne);
  });

  testWidgets('FEAT240 XC21 TC95 twelve agencies in Danger, twelve rows', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'other'),
      'agencyName': 'agency 0',
      'ratingSignals': [
        for (var at = 0; at < 12; at++)
          signal(
            'other',
            'lowered',
            name: 'agency $at',
            from: 'AAA',
            to: 'AA',
            on: '2026-10-09',
          ),
      ],
    });
    final (tone, lines) = boxes(tester).single;
    expect(tone, MessageTone.danger);
    expect(lines, hasLength(13));
    expect(lines.first, 'Danger: 12 agencies lowered it');
    expect(find.text('1 risk sign: Rating lowered'), findsOne);
  });

  testWidgets('FEAT240 XC28 TC96 TC97 withdrawn is told by sign and word', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await show(tester, {
      ...shownRating('AA', 'crisil'),
      'ratingHistory': [
        history('crisil', [
          ('AA', '2026-03-02', 'ratedAgain'),
          (null, null, 'withdrawn'),
        ]),
      ],
    });
    await tapMore(tester);
    expect(colorOf(tester, 'Withdrawn'), AppColor.warning);
    expect(colorOf(tester, 'Rated again'), AppColor.slate);
    expect(
      find.bySemanticsLabel('CRISIL, no rating, Date not known, Withdrawn'),
      findsOne,
    );
    handle.dispose();
  });

  testWidgets('FEAT240 XC29 TC98 lowered and supported: red first', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA(CE)', 'care'),
      'ratingSignals': [
        signal(
          'care',
          'lowered',
          from: 'AAA(CE)',
          to: 'AA(CE)',
          on: '2026-10-09',
        ),
      ],
    });
    expect(tones(tester), [MessageTone.danger, MessageTone.support]);
    expect(find.text('AAA(CE) to AA(CE) in Oct 2026'), findsOne);
  });

  testWidgets('FEAT240 XC29 TC99 support of another agency opens no box', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'care'),
      'agenciesDiffer': true,
      'agencyRatings': [
        rated('icra', 'AA+(CE)', '2026-03-02'),
        rated('care', 'AA', '2026-02-02'),
      ],
    });
    expect(tones(tester), [MessageTone.caution]);
    expect(find.text('AA+(CE)'), findsOne);
    expect(find.textContaining('risk sign'), findsNothing);
  });

  testWidgets('FEAT240 XC29 TC100 a low rating with support has both', (
    tester,
  ) async {
    await show(tester, shownRating('BB+(CE)', 'care'));
    expect(tones(tester), [MessageTone.support]);
    expect(find.text('1 risk sign: Rating BB+(CE)'), findsOne);
    expect(colorOf(tester, 'BB+(CE)'), AppColor.error);
    await show(tester, fiveBoxes);
    expect(tones(tester), [
      MessageTone.danger,
      MessageTone.caution,
      MessageTone.caution,
      MessageTone.good,
      MessageTone.support,
    ]);
  });

  testWidgets('FEAT240 XC29 TC101 five boxes at 320 dp and 200 percent', (
    tester,
  ) async {
    smallAndLarge(tester);
    await show(tester, fiveBoxes);
    expect(tester.takeException(), isNull);
    expect(boxes(tester), hasLength(5));
    Rect? above;
    for (final one in find.byType(MessageBox).evaluate()) {
      final now = tester.getRect(find.byWidget(one.widget));
      expect(now.right, lessThanOrEqualTo(320));
      if (above != null) expect(now.top, greaterThanOrEqualTo(above.bottom));
      above = now;
    }
  });

  testWidgets('FEAT240 AC1 TC102 three dangers, then no end date', (
    tester,
  ) async {
    await showLate(tester, {
      ...shownRating('AA-', 'care'),
      'maturityDate': ended,
      'secured': false,
      'ratingSignals': [careLowered],
    });
    expect(
      colorOf(tester, '3 risk signs: Already ended, Rating lowered, Unsecured'),
      AppColor.error,
    );
    await showLate(tester, {'maturityDate': null, 'noEndDate': true});
    expect(inBox('Maturity Date', 'No end date'), findsOne);
    expect(colorOf(tester, '1 risk sign: No end date'), AppColor.error);
  });

  testWidgets('FEAT240 AC2 TC103 the cover, its text and the way back', (
    tester,
  ) async {
    await show(tester, cover(110, text: charge));
    void form() {
      expect(inBox('Security', 'Secured'), findsOne);
      expect(colorOf(tester, '110% covered'), AppColor.success);
      expect(find.text('Assets cover 110% of principal.'), findsOne);
    }

    form();
    await tapMore(tester);
    expect(window(tester), contains(howSecured));
    expect(find.textContaining(charge, findRichText: true), findsOne);
    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    expect(find.byType(AlertDialog), findsNothing);
    form();
  });

  testWidgets('FEAT240 AC2 TC104 unsecured: red, no tag and no More', (
    tester,
  ) async {
    await show(tester, {'secured': false});
    expect(colorOf(tester, 'Unsecured'), AppColor.error);
    expect(colorOf(tester, noAssets), AppColor.error);
    expect(find.textContaining('over'), findsNothing);
    expect(more, findsNothing);
  });

  testWidgets('FEAT240 AC3 TC105 four boxes, the window and the way back', (
    tester,
  ) async {
    await show(tester, {...fiveBoxes, ...shownRating('AA-', 'care')});
    const four = [
      MessageTone.danger,
      MessageTone.caution,
      MessageTone.caution,
      MessageTone.good,
    ];
    expect(tones(tester), four);
    await tapMore(tester);
    expect(
      window(tester),
      containsAll(['Rating history', 'CARE', 'Oct 2026', 'AA-(CE)']),
    );
    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    expect(tones(tester), four);
  });

  testWidgets('FEAT240 AC3 TC106 a rating that never changed is calm', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'care'),
      'ratingHistory': [
        history('care', [('AA', '2019-10-05', 'firstRating')]),
      ],
    });
    expect(boxes(tester), isEmpty);
    expect(find.textContaining('Danger'), findsNothing);
    await tapMore(tester);
    expect(window(tester).where((one) => one == 'First rating'), hasLength(1));
    expect(window(tester), isNot(contains('Lowered')));
  });

  testWidgets('FEAT240 XC31 TC108 the eye never hides cover and ratings', (
    tester,
  ) async {
    await show(tester, {...fiveBoxes, ...cover(110, text: charge)});
    for (final eye in ['Show amounts', 'Hide amounts']) {
      await tester.tap(find.byTooltip(eye));
      await tester.pumpAndSettle();
      expect(find.text('110% covered'), findsOne, reason: eye);
      expect(find.text('AA to AA- in Oct 2026'), findsOne, reason: eye);
      expect(inBox('Rating', 'AA-(CE)'), findsOne, reason: eye);
    }
  });
}
