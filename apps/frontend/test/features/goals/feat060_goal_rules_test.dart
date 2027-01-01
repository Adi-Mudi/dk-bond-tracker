import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/domain/usecases/goal_draft.dart';
import 'package:app/features/goals/domain/usecases/goal_order.dart';
import 'package:app/features/goals/domain/usecases/shown_months.dart';
import 'package:app/features/goals/domain/usecases/this_month.dart';
import 'package:flutter_test/flutter_test.dart';

Goal goal(
  String id,
  GoalState state, {
  GoalMonth? end,
  int saved = 0,
  int target = 100,
}) => Goal(
  id: id,
  name: id,
  start: GoalMonth.of(2026, 1),
  end: end ?? GoalMonth.of(2027, 1),
  monthly: 10,
  saved: saved,
  target: target,
  totalMonths: 13,
  completed: 0,
  missed: 0,
  state: state,
);

const full = GoalDraft(
  name: 'Emergency Fund',
  startMonth: 7,
  startYear: 2026,
  endMonth: 10,
  endYear: 2028,
  amount: '25,000',
);

List<GoalMonthRow> rows(GoalMonth from, GoalMonth to) => [
  for (var at = from; at.index <= to.index; at = at.plus(1))
    GoalMonthRow(
      month: at,
      target: 1,
      invested: 0,
      returns: 0,
      running: 0,
      state: GoalMonthState.later,
    ),
];

void main() {
  test(
    'FEAT060 TC12 a month knows its year, its neighbour and the distance',
    () {
      final dec = GoalMonth.of(2026, 12);
      expect((dec.year, dec.month), (2026, 12));
      expect((dec.plus(1).year, dec.plus(1).month), (2027, 1));
      expect(GoalMonth.of(2028, 10).index - dec.index, 22);
    },
  );

  test(
    'FEAT060 TC12 this month is the month in India, not that of the phone',
    () {
      expect(thisMonth(DateTime.utc(2026, 12, 31, 18, 29)).month, 12);
      expect(thisMonth(DateTime.utc(2026, 12, 31, 18, 30)).month, 1);
    },
  );

  test('FEAT060 TC14 empty boxes are needed, in the order of the form', () {
    expect(const GoalDraft().slips, {
      GoalBox.name: GoalSlip.needed,
      GoalBox.start: GoalSlip.needed,
      GoalBox.end: GoalSlip.needed,
      GoalBox.amount: GoalSlip.needed,
    });
    expect(const GoalDraft().slips.keys, GoalBox.values);
    expect(const GoalDraft(name: '  ').slips[GoalBox.name], GoalSlip.needed);
    expect(
      const GoalDraft(startMonth: 1).slips[GoalBox.start],
      GoalSlip.needed,
      reason: 'a month without its year',
    );
    expect(full.slips, isEmpty);
  });

  test('FEAT060 TC17 a name needs a letter or a number', () {
    for (final empty in ['---', ' - . ', '₹', '🎓']) {
      final slips = full.copyWith(name: empty).slips;
      expect(slips, {GoalBox.name: GoalSlip.needed}, reason: empty);
      expect(full.copyWith(name: empty).input, isNull);
    }
    for (final right in ['2027', 'கல்வி', '- A -', '१२', 'É', '½']) {
      expect(full.copyWith(name: right).slips, isEmpty, reason: right);
    }
  });

  test('FEAT060 TC15 the end month comes after the start month', () {
    GoalSlip? end(int month, int year) =>
        full.copyWith(endMonth: month, endYear: year).slips[GoalBox.end];
    expect(end(7, 2026), GoalSlip.endBeforeStart);
    expect(end(6, 2026), GoalSlip.endBeforeStart);
    expect(end(8, 2026), isNull);
  });

  test('FEAT060 TC15 the amount: numbers, above 0, two decimals', () {
    GoalSlip? slip(String typed) =>
        full.copyWith(amount: typed).slips[GoalBox.amount];
    for (final right in ['1', '10,000', '₹ 2,00,000', '1500.5', '0.01']) {
      expect(slip(right), isNull, reason: right);
    }
    for (final wrong in ['ten', '.', '1e5', '1.2.3', '--5']) {
      expect(slip(wrong), GoalSlip.notNumber, reason: wrong);
    }
    for (final low in ['0', '0.00', '-5']) {
      expect(slip(low), GoalSlip.notAboveZero, reason: low);
    }
    expect(slip('1.005'), GoalSlip.tooManyDecimals);
    expect(slip('9' * 30), GoalSlip.tooLarge);
  });

  test(
    'FEAT060 TC11 FEAT061 FEAT062 total months and target come by themselves',
    () {
      expect(full.totalMonths, 28);
      expect(full.target, 70000000);
      expect(full.copyWith(amount: '0.07').target, 28 * 7);
      expect(full.copyWith(amount: 'x').target, isNull);
      expect(full.copyWith(endYear: 2020).totalMonths, isNull);
      expect(full.copyWith(endYear: 2020).target, isNull);
    },
  );

  test(
    'FEAT060 TC19 FEAT063 what is saved: the name without outer spaces, paise',
    () {
      final input = full.copyWith(name: '  My goal ', amount: '1,500.5').input!;
      expect(input.name, 'My goal');
      expect(input.monthly, 150050);
      expect(input.start, GoalMonth.of(2026, 7));
      expect(input.end, GoalMonth.of(2028, 10));
      expect(const GoalDraft().input, isNull);
    },
  );

  test(
    'FEAT060 TC21 FEAT074 a saved goal fills the form and gives the same back',
    () {
      final saved = goal('Fund', GoalState.onTrack);
      final input = GoalDraft.of(saved).input!;
      expect(input.name, 'Fund');
      expect((input.start, input.end), (saved.start, saved.end));
      expect(input.monthly, saved.monthly);
    },
  );

  test('FEAT060 TC31 something typed is counted, an empty form is not', () {
    expect(const GoalDraft().isEmpty, isTrue);
    expect(const GoalDraft(endYear: 2030).isEmpty, isFalse);
    expect(const GoalDraft(amount: '1').isEmpty, isFalse);
  });

  test(
    'FEAT060 TC1 FEAT081 open goals by end date, then completed, then archived',
    () {
      final sorted = inOrder([
        goal('archived', GoalState.archived, end: GoalMonth.of(2026, 2)),
        goal('done', GoalState.completed, end: GoalMonth.of(2026, 2)),
        goal('late', GoalState.behind, end: GoalMonth.of(2029, 1)),
        goal('soon', GoalState.dueSoon, end: GoalMonth.of(2027, 2)),
      ]);
      expect(
        [for (final one in sorted) one.id],
        ['soon', 'late', 'done', 'archived'],
      );
    },
  );

  test('FEAT060 TC2 FEAT057 the rail is never longer than full, also without a target', () {
    expect(goal('a', GoalState.onTrack, saved: 25).progress, 0.25);
    expect(goal('a', GoalState.completed, saved: 250).progress, 1);
    expect(goal('a', GoalState.completed, target: 0).progress, 1);
  });

  group('FEAT070 TC7 FEAT066 which months show first', () {
    List<String> shown(GoalMonth from, GoalMonth to, GoalMonth now) => [
      for (final part in shownMonths(rows(from, to), now))
        switch (part) {
          ShownMonth(:final row) => '${row.month.month}/${row.month.year}',
          HiddenMonths(:final count) => '+$count',
        },
    ];

    test('FEAT070 TC7 Child Education Fund: eight rows and 20 more months', () {
      expect(
        shown(
          GoalMonth.of(2026, 7),
          GoalMonth.of(2028, 10),
          GoalMonth.of(2026, 12),
        ),
        [
          ...['7/2026', '8/2026', '9/2026', '10/2026', '11/2026', '12/2026'],
          ...['1/2027', '+20', '10/2028'],
        ],
      );
    });

    test(
      'FEAT070 TC8 a finished goal shows its last six months and the first',
      () {
        expect(
          shown(
            GoalMonth.of(2024, 1),
            GoalMonth.of(2024, 12),
            GoalMonth.of(2026, 12),
          ),
          [
            ...['1/2024', '+5', '7/2024', '8/2024', '9/2024', '10/2024'],
            ...['11/2024', '12/2024'],
          ],
        );
      },
    );

    test(
      'FEAT070 TC8 a goal that starts later shows its first three and the last',
      () {
        expect(
          shown(
            GoalMonth.of(2028, 1),
            GoalMonth.of(2028, 12),
            GoalMonth.of(2026, 12),
          ),
          ['1/2028', '2/2028', '3/2028', '+8', '12/2028'],
        );
      },
    );

    test('FEAT070 TC8 a short goal has no hidden months', () {
      final all = shown(
        GoalMonth.of(2026, 1),
        GoalMonth.of(2026, 6),
        GoalMonth.of(2026, 12),
      );
      expect(all, hasLength(6));
    });
  });
}
