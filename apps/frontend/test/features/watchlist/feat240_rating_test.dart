@Tags(['feat240'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/usecases/rating_list.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_table.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';
import 'package:app/features/watchlist/presentation/widgets/state_pill.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show colorOf, inBox, show;

typedef Json = Map<String, Object?>;

Json rated(String agency, String rating, String? on, {String? name}) => {
  'agency': agency,
  'agencyName': name,
  'rating': rating,
  'ratedOn': on,
};

Json signal(
  String agency,
  String kind, {
  String? name,
  String? from,
  String? to,
  String? on,
  String? first,
  String? firstOn,
  bool isFirst = true,
}) => {
  'agency': agency,
  'agencyName': name,
  'signal': kind,
  'from': from,
  'to': to,
  'on': on,
  'first': first == null
      ? null
      : {'rating': first, 'on': firstOn, 'isFirstRating': isFirst},
};

Json history(
  String agency,
  List<(String?, String?, String)> changes, {
  (String, String)? latest,
}) => {
  'agency': agency,
  'latest': latest == null ? null : {'rating': latest.$1, 'on': latest.$2},
  'agencyName': null,
  'changes': [
    for (final (rating, on, change) in changes)
      {'rating': rating, 'on': on, 'change': change},
  ],
};

final careLowered = signal(
  'care',
  'lowered',
  from: 'AA',
  to: 'AA-',
  on: '2026-10-09',
  first: 'AA',
  firstOn: '2019-10-05',
);

Json shownRating(String rating, String agency) => {
  'rating': rating,
  'agency': agency,
  'unrated': false,
};

/// Every message box from top to bottom: tone, title and its rows.
List<(MessageTone, List<String>)> boxes(WidgetTester tester) => [
  for (final box in find.byType(MessageBox).evaluate())
    (
      (box.widget as MessageBox).tone,
      [
        for (final text
            in find
                .descendant(
                  of: find.byWidget(box.widget),
                  matching: find.byType(Text),
                )
                .evaluate())
          (text.widget as Text).data!,
      ],
    ),
];

void main() {
  setUpAll(loadFonts);

  for (final (row, signals, tone, lines) in [
    (
      'row 1',
      [
        signal(
          'care',
          'belowFirst',
          from: 'AA-',
          to: 'AA',
          on: '2026-01-10',
          first: 'AA+',
          firstOn: '2019-10-05',
        ),
      ],
      MessageTone.danger,
      [
        'Danger: CARE below first rating',
        'AA- to AA in Jan 2026',
        'First rating: AA+ in Oct 2019',
      ],
    ),
    (
      'row 2',
      [careLowered],
      MessageTone.danger,
      [
        'Danger: CARE lowered it',
        'AA to AA- in Oct 2026',
        'First rating: AA in Oct 2019',
      ],
    ),
    (
      'row 4',
      [
        signal(
          'care',
          'raised',
          from: 'AA-',
          to: 'AA',
          on: '2026-01-10',
          first: 'AA',
          firstOn: '2019-10-05',
        ),
      ],
      MessageTone.good,
      [
        'CARE raised it',
        'AA- to AA in Jan 2026',
        'First rating: AA in Oct 2019',
      ],
    ),
    (
      'row 8',
      [
        signal(
          'care',
          'belowFirst',
          from: 'AA-',
          to: 'AA',
          on: '2026-01-10',
          first: 'AA+',
          firstOn: '2019-10-05',
          isFirst: false,
        ),
      ],
      MessageTone.danger,
      [
        'Danger: CARE below first known rating',
        'AA- to AA in Jan 2026',
        'First known: AA+ in Oct 2019',
      ],
    ),
    (
      'row 9',
      [
        signal(
          'care',
          'lowered',
          from: 'AA',
          to: 'AA-',
          first: 'AA',
          isFirst: false,
        ),
      ],
      MessageTone.danger,
      [
        'Danger: CARE lowered it',
        'AA to AA-, date not known',
        'First known: AA, date not known',
      ],
    ),
    (
      'row 10',
      [signal('care', 'lowered', to: 'A', on: '2018-10-01')],
      MessageTone.danger,
      ['Danger: CARE lowered it to A', 'In Oct 2018'],
    ),
    (
      'row 11',
      [
        signal('care', 'lowered', from: 'AA', to: 'AA-', on: '2026-10-09'),
        signal(
          'icra',
          'belowFirst',
          from: 'AA-',
          to: 'AA',
          on: '2026-01-10',
          first: 'AA+',
          firstOn: '2019-10-05',
        ),
      ],
      MessageTone.danger,
      [
        'Danger: 2 agencies lowered it',
        'CARE: AA to AA- in Oct 2026',
        'ICRA: below AA+ of Oct 2019',
      ],
    ),
    (
      'row 12',
      [
        for (final agency in ['care', 'icra'])
          signal(agency, 'belowFirst', first: 'AA+', firstOn: '2019-10-05'),
      ],
      MessageTone.danger,
      [
        'Danger: 2 agencies below first rating',
        'CARE: below AA+ of Oct 2019',
        'ICRA: below AA+ of Oct 2019',
      ],
    ),
    (
      'two raises',
      [
        signal('crisil', 'raised', from: 'AA', to: 'AA+', on: '2025-06-01'),
        signal('icra', 'raised', from: 'A', to: 'AA', on: '2021-02-01'),
      ],
      MessageTone.good,
      [
        '2 agencies raised it',
        'CRISIL: AA to AA+ in Jun 2025',
        'ICRA: A to AA in Feb 2021',
      ],
    ),
    (
      'no earlier rating',
      [signal('care', 'raised', to: 'A', on: '2018-10-01')],
      MessageTone.good,
      ['CARE raised it to A', 'In Oct 2018'],
    ),
  ]) {
    testWidgets('FEAT240 XC21 XC24 TC71 TC73 TC82 $row', (tester) async {
      await show(tester, {
        ...shownRating('AA', 'crisil'),
        'ratingSignals': signals,
      });
      expect(boxes(tester), [(tone, lines)].map(equalsBox).toList());
    });
  }

  testWidgets('FEAT240 XC21 TC71 TC72 the boxes are red only for its agency', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA-', 'care'),
      'ratingSignals': [careLowered],
      'secured': false,
      'payoutCycle': 'atMaturity',
    });
    expect(colorOf(tester, 'AA-'), AppColor.error);
    expect(colorOf(tester, 'CARE'), AppColor.error);
    const line = '3 risk signs: Rating lowered, Unsecured, At maturity';
    expect(find.widgetWithText(StatePill, line), findsOne);
    expect(colorOf(tester, line), AppColor.error);

    await show(tester, {
      ...shownRating('A+', 'icra'),
      'ratingSignals': [careLowered],
    });
    expect(colorOf(tester, 'A+'), isNot(AppColor.error));
    expect(colorOf(tester, 'ICRA'), isNot(AppColor.error));
    expect(find.text('1 risk sign: Rating lowered'), findsOne);
  });

  testWidgets('FEAT240 XC21 TC71 a lowering to BB+ counts as two signs', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('BB+', 'care'),
      'ratingSignals': [
        signal('care', 'lowered', from: 'BBB-', to: 'BB+', on: '2026-10-09'),
        signal('icra', 'belowFirst', first: 'A', firstOn: '2019-10-05'),
      ],
    });
    expect(find.text('2 risk signs: Rating lowered, Rating BB+'), findsOne);
  });

  testWidgets('FEAT240 XC24 TC77 TC80 four boxes in order, then the history', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA-', 'care'),
      'agenciesDiffer': true,
      'agencyRatings': [
        rated('care', 'AA-', '2026-10-09'),
        rated('icra', 'AA', '2026-03-02'),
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
        history('care', [('AA-', '2026-10-09', 'lowered')]),
      ],
    });
    final seen = boxes(tester);
    expect(
      [for (final (tone, _) in seen) tone],
      [
        MessageTone.danger,
        MessageTone.caution,
        MessageTone.caution,
        MessageTone.good,
      ],
    );
    expect(seen[1].$2, ['CARE watches this rating, it may be lowered']);
    expect(seen[2].$2, [
      'Agencies differ',
      ...['CARE', 'AA-', 'Oct 2026', 'Latest'],
      ...['ICRA', 'AA', 'Mar 2026', 'Latest'],
      ...['CRISIL', 'AA+', 'Jun 2025', 'Latest'],
    ]);
    expect(
      tester.getTopLeft(find.text('Rating history')).dy,
      greaterThan(tester.getBottomLeft(find.byType(MessageBox).last).dy),
    );
  });

  testWidgets(
    'FEAT240 XC23 TC77 TC79 equal ratings are grey, no date is named',
    (tester) async {
      await show(tester, {
        ...shownRating('AA', 'crisil'),
        'agencyRatings': [
          rated('crisil', 'AA', '2026-03-02'),
          rated('other', 'AA', null, name: 'brickwork ratings'),
        ],
      });
      expect(boxes(tester), [
        equalsBox((
          MessageTone.plain,
          [
            'All ratings',
            ...['CRISIL', 'AA', 'Mar 2026', 'Latest'],
            ...['Brickwork Ratings', 'AA', 'Date not known', 'Latest'],
          ],
        )),
      ]);
    },
  );

  test('FEAT240 XC23 TC95 an old lowest rating gets a fourth row', () {
    AgencyRating one(String agency, String rating) =>
        AgencyRating(agency: Agency(agency), rating: rating);
    List<String> shown(List<AgencyRating> all, String? rating) => [
      for (final one in ratingsOnForm(all, rating))
        '${one.agency.code} ${one.rating}',
    ];
    final three = [
      one('icra', 'AA'),
      one('crisil', 'AA+'),
      one('acuite', 'AA'),
    ];
    const newest = ['icra AA', 'crisil AA+', 'acuite AA'];
    expect(shown([...three, one('x', 'AA'), one('care', 'A+')], 'AA'), [
      ...newest,
      'care A+',
    ]);
    expect(shown([...three, one('care', 'AA(CE)')], 'AA'), newest);
    expect(shown([...three, one('care', 'A+'), one('x', 'A+')], 'AA'), [
      ...newest,
      'care A+',
    ]);
    expect(shown([...three, one('x', 'A'), one('y', 'BB+')], 'AA'), [
      ...newest,
      'y BB+',
    ]);
    expect(shown([one('care', 'D'), ...three], 'AA'), [
      'care D',
      'icra AA',
      'crisil AA+',
    ]);
    expect(shown([...three, one('x', 'strange')], 'AA'), newest);
  });

  for (final (count, last) in [
    (4, 'and 1 more agency'),
    (12, 'and 9 more agencies'),
  ]) {
    testWidgets('FEAT240 XC23 TC79 $count agencies end with "$last"', (
      tester,
    ) async {
      await show(tester, {
        ...shownRating('AA', 'other'),
        'agencyName': 'agency 0',
        'agencyRatings': [
          for (var at = 0; at < count; at++)
            rated('other', 'AA', '2026-03-02', name: 'agency $at'),
        ],
      });
      expect(boxes(tester).single.$2.last, last);
      expect(find.text('Agency 2'), findsOne);
      expect(find.text('Agency 3'), findsNothing);
    });
  }

  testWidgets(
    'FEAT240 XC23 TC79 a second row of one agency is no more agency',
    (tester) async {
      await show(tester, {
        ...shownRating('BB', 'care'),
        'agenciesDiffer': true,
        'agencyRatings': [
          rated('icra', 'AA', '2026-03-02'),
          rated('crisil', 'AA', '2026-02-02'),
          rated('care', 'AA', '2026-01-02'),
          rated('care', 'BB', null),
        ],
      });
      expect(find.textContaining('more agenc'), findsNothing);
    },
  );

  for (final (rating, support) in [
    ('AAA(CE)', true),
    ('AAA', false),
    ('AA(SO)', false),
    ('D(CE)', false),
  ]) {
    testWidgets('FEAT240 XC29 TC98 TC99 $rating support box: $support', (
      tester,
    ) async {
      await show(tester, shownRating(rating, 'care'));
      expect(boxes(tester), [
        if (support)
          equalsBox((
            MessageTone.support,
            [
              'Extra support (CE)',
              'A guarantee or similar support makes this rating higher.',
            ],
          )),
      ]);
    });
  }

  testWidgets('FEAT240 XC21 TC71 row 13 the name of an agency, never "Other"', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'other'),
      'agencyName': 'infomerics',
    });
    expect(inBox('Rating Agency', 'Infomerics'), findsOne);
    await show(tester, shownRating('AA', 'other'));
    expect(inBox('Rating Agency', 'Another agency'), findsOne);
  });

  testWidgets('FEAT240 XC28 TC92 TC96 TC97 the window with every change', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA-', 'care'),
      'ratingHistory': [
        history('care', [
          ('AA-', '2026-10-09', 'lowered'),
          ('AA', '2023-02-01', 'raised'),
          ('AA', '2019-10-05', 'firstRating'),
        ]),
        history('crisil', [
          ('AA', '2026-03-02', 'ratedAgain'),
          (null, '2025-11-02', 'withdrawn'),
          ('AA', null, 'firstKnown'),
        ]),
      ],
    });
    final more = find.widgetWithText(TextButton, 'More');
    await tester.ensureVisible(more);
    await tester.tap(more);
    await tester.pumpAndSettle();
    final window = find.byType(AlertDialog);
    final texts = [
      for (final text
          in find
              .descendant(of: window, matching: find.byType(Text))
              .evaluate())
        (text.widget as Text).data,
    ];
    expect(texts, [
      'Rating history',
      ...['CARE', 'AA-', 'Oct 2026', '▼ Lowered'],
      ...['CARE', 'AA', 'Feb 2023', '▲ Raised'],
      ...['CARE', 'AA', 'Oct 2019', 'First rating'],
      ...['CRISIL', 'AA', 'Mar 2026', 'Rated again'],
      ...['CRISIL', '–', 'Nov 2025', 'Withdrawn'],
      ...['CRISIL', 'AA', 'Date not known', 'First known'],
      'Close',
    ]);
    expect(colorOf(tester, 'Withdrawn'), AppColor.warning);
    expect(
      find.descendant(of: window, matching: find.byIcon(Icons.close)),
      findsOne,
    );
    expect(
      find.bySemanticsLabel('CRISIL, no rating, November 2025, Withdrawn'),
      findsOne,
    );
    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    expect(window, findsNothing);
    expect(inBox('Rating', 'AA-'), findsOne);
  });

  for (final (name, changes, latest, rows) in [
    (
      'the same rating again has two rows',
      [('AA', '2023-11-20', 'firstKnown')],
      ('AA', '2026-12-04'),
      [
        ['CRISIL', 'AA', 'Dec 2026', 'Latest'],
        ['CRISIL', 'AA', 'Nov 2023', 'First known'],
      ],
    ),
    (
      'only one day has one row',
      [('AA', '2026-12-04', 'firstRating')],
      ('AA', '2026-12-04'),
      [
        ['CRISIL', 'AA', 'Dec 2026', 'Latest'],
      ],
    ),
    (
      'the day of a change is named once',
      [('AA-', '2026-12-04', 'lowered'), ('AA', null, 'firstKnown')],
      ('AA-', '2026-12-04'),
      [
        ['CRISIL', 'AA-', 'Dec 2026', '▼ Lowered'],
        ['CRISIL', 'AA', 'Date not known', 'First known'],
      ],
    ),
    (
      'said again after a change',
      [('AA-', '2025-02-04', 'lowered'), ('AA', '2023-11-20', 'firstKnown')],
      ('AA-', '2026-12-04'),
      [
        ['CRISIL', 'AA-', 'Dec 2026', 'Latest'],
        ['CRISIL', 'AA-', 'Feb 2025', '▼ Lowered'],
        ['CRISIL', 'AA', 'Nov 2023', 'First known'],
      ],
    ),
    (
      'a first day nobody knows',
      [('AA', null, 'firstKnown')],
      ('AA', '2026-12-04'),
      [
        ['CRISIL', 'AA', 'Dec 2026', 'Latest'],
        ['CRISIL', 'AA', 'Date not known', 'First known'],
      ],
    ),
  ]) {
    testWidgets('FEAT240 XC28 TC112 the latest day: $name', (tester) async {
      await show(tester, {
        ...shownRating('AA', 'crisil'),
        'ratingHistory': [history('crisil', changes, latest: latest)],
      });
      final more = find.widgetWithText(TextButton, 'More');
      await tester.ensureVisible(more);
      await tester.tap(more);
      await tester.pumpAndSettle();
      expect(
        [
          for (final text
              in find
                  .descendant(
                    of: find.byType(RatingTable),
                    matching: find.byType(Text),
                  )
                  .evaluate())
            (text.widget as Text).data,
        ],
        [for (final row in rows) ...row],
      );
      if (rows.first.last == 'Latest') {
        expect(colorOf(tester, 'Latest'), AppColor.slate);
      }
    });
  }

  for (final (width, letters) in [
    (411.0, 1.0),
    (411.0, 1.15),
    (411.0, 1.3),
    (360.0, 1.0),
    (360.0, 1.15),
    (360.0, 1.3),
    (320.0, 1.0),
    (320.0, 1.3),
  ]) {
    testWidgets('FEAT240 XC28 TC113 no line is broken: $width dp, $letters', (
      tester,
    ) async {
      tester.view.physicalSize = Size(width, 800);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = letters;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      final months = [
        for (var at = 1; at <= 12; at++) '2026-${'$at'.padLeft(2, '0')}-02',
      ];
      await show(tester, {
        ...shownRating('AA', 'crisil'),
        'agenciesDiffer': true,
        'agencyRatings': [
          rated('crisil', 'AA', '2026-12-04'),
          rated('other', 'AA+', '2026-08-04', name: 'Brickwork'),
          rated('indiaRatings', 'AA+', '2026-11-04'),
        ],
        'ratingHistory': [
          {
            ...history('other', [
              for (final month in months.reversed) ('AA+', month, 'ratedAgain'),
              (null, '2025-11-02', 'withdrawn'),
            ]),
            'agencyName': 'Brickwork',
          },
        ],
      });
      void expectWhole(Finder place) {
        final texts = find.descendant(of: place, matching: find.byType(Text));
        expect(texts, findsWidgets);
        if (width > 400 && letters < 1.2) {
          expect(
            find.descendant(of: place, matching: find.byType(Table)),
            findsOne,
          );
        }
        for (final one in texts.evaluate()) {
          final said = (one.widget as Text).data!;
          final drawn = tester.renderObject<RenderParagraph>(
            find.descendant(
              of: find.byElementPredicate((element) => element == one),
              matching: find.byType(RichText),
            ),
          );
          final lines = drawn
              .getBoxesForSelection(
                TextSelection(baseOffset: 0, extentOffset: said.length),
              )
              .map((box) => box.top)
              .toSet()
              .length;
          final most = RegExp('^[A-Z][a-z]{2} 20').hasMatch(said)
              ? 1
              : said.split(' ').length;
          expect(lines, lessThanOrEqualTo(most), reason: said);
        }
      }

      final list = find.byType(RatingTable);
      await tester.ensureVisible(list);
      expectWhole(list);
      final more = find.widgetWithText(TextButton, 'More');
      await tester.ensureVisible(more);
      await tester.tap(more);
      await tester.pumpAndSettle();
      expectWhole(
        find.descendant(of: find.byType(AlertDialog), matching: list),
      );
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('FEAT240 XC28 TC93 one known rating has the row, also ended', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA', 'icra'),
      'maturityDate': '2014-03-14',
      'ratingHistory': [
        history('icra', [('AA', null, 'firstKnown')]),
      ],
    });
    expect(find.text('Rating history'), findsOne);
    expect(find.widgetWithText(TextButton, 'More'), findsOne);
  });

  testWidgets('FEAT240 XC28 TC93 no known rating has no row Rating history', (
    tester,
  ) async {
    await show(tester, shownRating('AA', 'care'));
    expect(find.text('Rating history'), findsNothing);
  });

  test('FEAT240 XC26 TC86 TalkBack reads ratings and months in full', () {
    expect(
      spoken('Danger: CARE lowered it. AA to AA- in Oct 2026'),
      'Danger: CARE lowered it. AA to AA minus in October 2026',
    );
    expect(spoken('AA+(CE), May 2024'), 'AA plus C E, May 2024');
    expect(spoken('Extra support (CE)'), 'Extra support C E');
  });

  for (final height in [640.0, 800.0]) {
    testWidgets('FEAT240 XC26 TC86 320 dp, letters 200 %, height $height', (
      tester,
    ) async {
      tester.view.physicalSize = Size(320, height);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await show(tester, {
        ...shownRating('AAA(CE)', 'indiaRatings'),
        'agenciesDiffer': true,
        'agencyRatings': [
          for (final agency in ['indiaRatings', 'care', 'icra', 'crisil'])
            rated(agency, 'AAA(CE)', '2026-10-09'),
        ],
        'ratingSignals': [
          careLowered,
          signal('icra', 'raised', from: 'A', to: 'AA', on: '2021-02-01'),
        ],
        'negativeWatches': [
          {'agency': 'indiaRatings', 'agencyName': null},
        ],
        'ratingHistory': [
          for (final agency in ['indiaRatings', 'care', 'icra', 'crisil'])
            history(agency, [
              ('AAA(CE)', '2026-10-09', 'ratedAgain'),
              (null, '2025-11-02', 'withdrawn'),
              ('AAA(CE)', '2019-10-05', 'firstRating'),
            ]),
        ],
      });
      expect(tester.takeException(), isNull);
      final more = find.widgetWithText(TextButton, 'More');
      await tester.ensureVisible(more);
      await tester.tap(more);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('Close').hitTestable(), findsOne);
      expect(
        tester.getSize(find.widgetWithText(FilledButton, 'Close')).height,
        greaterThanOrEqualTo(48),
      );
    });
  }
}

Matcher equalsBox((MessageTone, List<String>) box) =>
    isA<(MessageTone, List<String>)>()
        .having((seen) => seen.$1, 'tone', box.$1)
        .having((seen) => seen.$2, 'lines', box.$2);
