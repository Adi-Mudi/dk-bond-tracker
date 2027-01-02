// The ten example bonds and a stand-in for the store. They live in the tests
// only: the app never shows an example to its owner.
import 'dart:async';
import 'dart:math' as math;

import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';

/// The day of all tests, as on the locked page.
final today = DateTime.utc(2026, 12, 30);

DateTime month(int year, int number) => DateTime.utc(year, number);
DateTime _monthOf(DateTime day) => DateTime.utc(day.year, day.month);
int _index(DateTime day) => day.year * 12 + day.month - 1;
DateTime _ofIndex(int index) => DateTime.utc(index ~/ 12, index % 12 + 1);

const _months = {
  PayoutCycle.monthly: 1,
  PayoutCycle.quarterly: 3,
  PayoutCycle.halfYearly: 6,
  PayoutCycle.annual: 12,
};

/// A bought bond with the facts of the locked page and the payouts of the
/// engine plan, in whole paise.
class ExampleBond {
  ExampleBond({
    required this.id,
    required this.company,
    required this.isin,
    required this.agency,
    required this.rating,
    required this.coupon,
    required this.faceValue,
    required this.cycle,
    required this.type,
    required this.quantity,
    required this.boughtOn,
    required this.broker,
    this.endsOn,
    this.startedOn,
    this.creditDay,
    this.secured = true,
    this.goal,
    this.fall,
    this.others = const [],
    this.ref,
    int missed = 0,
  }) {
    final past = plan.where((one) => one.day.isBefore(today)).toList();
    for (final one in past.take(math.max(0, past.length - missed))) {
      saved[_monthOf(one.day)] = ReceivedPayment(
        type: one.principalMinor > 0
            ? PaymentType.maturity
            : PaymentType.netInterest,
        amountMinor: one.expectedMinor,
        interestMinor: one.netMinor,
        tdsMinor: one.tdsMinor,
        principalMinor: one.principalMinor,
        creditedOn: one.day,
        remark: Remark.onTime,
      );
    }
  }

  final String id;
  final String company;
  final String isin;
  final String agency;
  final String rating;

  /// Hundredths of a percent.
  final int coupon;

  /// Rupees.
  final int faceValue;
  final PayoutCycle cycle;
  final IssuerType type;
  final int quantity;
  final DateTime boughtOn;
  final String broker;
  final String? ref;
  final DateTime? endsOn;
  final DateTime? startedOn;
  final int? creditDay;
  final bool secured;
  String? goal;
  final RatingFall? fall;
  final List<AgencyRating> others;
  final Map<DateTime, SavedPayment> saved = {};

  int get investedMinor => quantity * faceValue * 100;
  int get principalMinor => investedMinor;

  int _gross(int months) =>
      (quantity * faceValue * coupon * months + 600) ~/ 1200;

  late final List<PlannedPayout> plan = _plan();

  List<PlannedPayout> _plan() {
    final end = endsOn;
    final step = _months[cycle];
    if (step == null) {
      if (end == null) return const [];
      final days = math.max(365, end.difference(boughtOn).inDays);
      final gross = (_gross(12) * days + 182) ~/ 365;
      return [
        PlannedPayout(
          number: 1,
          day: end,
          grossMinor: gross,
          tdsMinor: tdsOf(gross),
          principalMinor: principalMinor,
        ),
      ];
    }
    final first = _index(startedOn ?? boughtOn);
    final far = _index(today) + 60;
    final last = end == null ? far - (far - first) % step : _index(end);
    final days = <DateTime>[];
    for (var at = last; at >= _index(boughtOn); at -= step) {
      final start = _ofIndex(at);
      final length = DateTime.utc(start.year, start.month + 1, 0).day;
      final day = at == last && end != null
          ? end
          : DateTime.utc(
              start.year,
              start.month,
              math.min(creditDay ?? 1, length),
            );
      if (day.isAfter(boughtOn)) days.insert(0, day);
    }
    final gross = _gross(step);
    return [
      for (final (at, day) in days.indexed)
        PlannedPayout(
          number: at + 1,
          day: day,
          grossMinor: gross,
          tdsMinor: tdsOf(gross),
          principalMinor: day == end ? principalMinor : 0,
        ),
    ];
  }

  /// The last day after a maturity or an early exit.
  DateTime? get finishedOn {
    for (final one in saved.values) {
      if (one is EarlyExit) return one.on;
      if (one is ReceivedPayment && one.type == PaymentType.maturity) {
        return one.creditedOn;
      }
    }
    return null;
  }

  PlannedPayout? plannedIn(DateTime month) =>
      plan.where((one) => _monthOf(one.day) == month).firstOrNull;

  List<PayoutLine> get lines {
    final end = finishedOn;
    final months = {
      for (final one in plan)
        if (end == null || !one.day.isAfter(end)) _monthOf(one.day),
      ...saved.keys,
    }.toList()..sort();
    return [
      for (final isEnd in [false, true])
        for (final one in months)
          if (_ends(saved[one]) == isEnd) _line(one),
    ];
  }

  bool _ends(SavedPayment? one) => switch (one) {
    EarlyExit() || ReceivedPayment(type: PaymentType.maturity) => true,
    _ => false,
  };

  PayoutLine _line(DateTime month) {
    final planned = plannedIn(month);
    return switch (saved[month]) {
      ReceivedPayment(:final creditedOn, :final amountMinor) => (
        month: month,
        day: creditedOn,
        state: PayoutState.paid,
        amountMinor: amountMinor,
      ),
      EarlyExit(:final on, :final proceedsMinor) => (
        month: month,
        day: on,
        state: PayoutState.paid,
        amountMinor: proceedsMinor,
      ),
      NotForMe() => (
        month: month,
        day: planned!.day,
        state: PayoutState.notForMe,
        amountMinor: 0,
      ),
      null => (
        month: month,
        day: planned!.day,
        state: planned.day.isBefore(today)
            ? PayoutState.due
            : PayoutState.scheduled,
        amountMinor: planned.expectedMinor,
      ),
    };
  }

  Iterable<PayoutLine> _all(PayoutState state) =>
      lines.where((one) => one.state == state);

  int get receivedMinor =>
      _all(PayoutState.paid).fold(0, (sum, one) => sum + one.amountMinor);

  int get interestMinor => saved.values.fold(
    0,
    (sum, one) => sum + (one is ReceivedPayment ? one.interestMinor : 0),
  );

  BondState get state => finishedOn != null
      ? BondState.matured
      : _all(PayoutState.due).isNotEmpty || fall != null
      ? BondState.danger
      : endsOn != null && endsOn!.difference(today).inDays <= 90
      ? BondState.maturing
      : BondState.onGoing;

  HeldBond held(String? goalName) {
    final due = _all(PayoutState.due).firstOrNull;
    final (label, day) = state == BondState.matured
        ? (PayoutLabel.last, lines.last.day)
        : due != null
        ? (PayoutLabel.missed, due.day)
        : (PayoutLabel.next, _all(PayoutState.scheduled).firstOrNull?.day);
    return HeldBond(
      id: id,
      company: company,
      isin: isin,
      investedMinor: investedMinor,
      state: state,
      reason: state != BondState.danger
          ? null
          : due != null
          ? DangerReason.missedPayout
          : DangerReason.ratingLowered,
      payoutLabel: label,
      payoutDay: day,
      payoutsDue: _all(PayoutState.due).length,
      agency: agency,
      rating: rating,
      ratingLowered: fall != null,
      secured: secured,
      issuerType: type,
      cycle: cycle,
      broker: broker,
      brokerRef: ref ?? broker,
      goalName: goalName,
    );
  }

  /// A year has 365 days (D-05).
  double? get xirr {
    final end = finishedOn;
    final flows = [
      (boughtOn, -investedMinor),
      for (final one in _all(PayoutState.paid)) (one.day, one.amountMinor),
    ];
    if (flows.length < 2) return null;
    if (end == null) flows.add((today, investedMinor));
    double worth(double rate) => flows.fold(
      0,
      (sum, one) =>
          sum +
          one.$2 / math.pow(1 + rate, one.$1.difference(boughtOn).inDays / 365),
    );
    var (low, high) = (-0.95, 5.0);
    for (var turn = 0; turn < 60; turn++) {
      final middle = (low + high) / 2;
      worth(middle) > 0 ? low = middle : high = middle;
    }
    return (low * 10000).round() / 100;
  }
}

DateTime _day(int year, int month, int day) => DateTime.utc(year, month, day);

ExampleBond housing() => ExampleBond(
  id: 'h1',
  company: 'Example Housing Limited',
  isin: 'INE000S07086',
  agency: 'CRISIL',
  rating: 'A-',
  coupon: 960,
  faceValue: 1000,
  cycle: PayoutCycle.monthly,
  type: IssuerType.ncd,
  endsOn: _day(2028, 10, 15),
  creditDay: 15,
  quantity: 100,
  boughtOn: _day(2026, 8, 10),
  broker: 'GoldenPi',
  goal: 'g1',
  missed: 1,
);

ExampleBond cement({DateTime? endsOn}) => ExampleBond(
  id: 'h2',
  company: 'Example Cement Limited',
  isin: 'INE000T07076',
  agency: 'CRISIL',
  rating: 'AAA',
  coupon: 840,
  faceValue: 1000,
  cycle: PayoutCycle.quarterly,
  type: IssuerType.corporateBond,
  endsOn: endsOn ?? _day(2027, 2, 20),
  creditDay: 20,
  quantity: 50,
  boughtOn: _day(2025, 6, 12),
  broker: 'Zerodha-Kite',
);

ExampleBond roads() => ExampleBond(
  id: 'h3',
  company: 'Example Roads Limited',
  isin: 'INE000U07066',
  agency: 'ICRA',
  rating: 'AA+',
  coupon: 900,
  faceValue: 1000,
  cycle: PayoutCycle.monthly,
  type: IssuerType.ncd,
  endsOn: _day(2029, 1, 18),
  creditDay: 18,
  quantity: 10,
  boughtOn: _day(2026, 11, 5),
  broker: 'Grip',
  goal: 'g2',
);

ExampleBond steel() => ExampleBond(
  id: 'h4',
  company: 'Example Steel Limited',
  isin: 'INE000W07047',
  agency: 'CARE',
  rating: 'AA',
  coupon: 800,
  faceValue: 1000,
  cycle: PayoutCycle.monthly,
  type: IssuerType.ncd,
  endsOn: _day(2026, 11, 10),
  creditDay: 10,
  quantity: 30,
  boughtOn: _day(2026, 1, 2),
  broker: 'Zerodha-Kite',
  goal: 'g3',
);

ExampleBond energy() => ExampleBond(
  id: 'h5',
  company: 'Example Energy Limited',
  isin: 'INE000R07104',
  agency: 'CARE',
  rating: 'A+',
  coupon: 920,
  faceValue: 1000,
  cycle: PayoutCycle.halfYearly,
  type: IssuerType.corporateBond,
  endsOn: _day(2029, 9, 25),
  creditDay: 25,
  quantity: 20,
  boughtOn: _day(2026, 4, 2),
  broker: 'GoldenPi',
  fall: (agency: 'CARE', from: 'AA-', to: 'A+', on: _day(2026, 11, 12)),
  others: [(agency: 'ICRA', rating: 'AA-')],
);

/// The five bonds of the Watchlist, as if they were moved with every payout
/// left as Due.
ExampleBond finance({DateTime? boughtOn}) => ExampleBond(
  id: 'fin',
  company: 'Example Finance Limited',
  isin: 'INE000X01234',
  agency: 'CRISIL',
  rating: 'AA',
  coupon: 950,
  faceValue: 1000,
  cycle: PayoutCycle.monthly,
  type: IssuerType.ncd,
  endsOn: _day(2029, 3, 31),
  creditDay: 15,
  quantity: 100,
  boughtOn: boughtOn ?? _day(2026, 1, 10),
  broker: 'Grip',
  missed: 99,
);

/// One unit whose only payout for the owner pays the principal back.
ExampleBond metals() => ExampleBond(
  id: 'metals',
  company: 'Example Metals Limited',
  isin: 'INE000Y05678',
  agency: 'CRISIL',
  rating: 'AA',
  coupon: 12000,
  faceValue: 1000,
  cycle: PayoutCycle.annual,
  type: IssuerType.ncd,
  endsOn: _day(2026, 11, 30),
  creditDay: 30,
  quantity: 1,
  boughtOn: _day(2026, 11, 10),
  broker: 'Grip',
  missed: 1,
);

ExampleBond power() => ExampleBond(
  id: 'power',
  company: 'Example Power Limited',
  isin: 'INE000Z04321',
  agency: 'ICRA',
  rating: 'AA',
  coupon: 810,
  faceValue: 1000,
  cycle: PayoutCycle.annual,
  type: IssuerType.corporateBond,
  endsOn: _day(2027, 2, 27),
  creditDay: 27,
  quantity: 1,
  boughtOn: _day(2026, 1, 10),
  broker: 'GoldenPi',
  missed: 99,
);

ExampleBond infra() => ExampleBond(
  id: 'infra',
  company: 'Example Infra Limited',
  isin: 'INE000Y05678',
  agency: 'CARE',
  rating: 'AA-',
  coupon: 910,
  faceValue: 1000000,
  cycle: PayoutCycle.atMaturity,
  type: IssuerType.corporateBond,
  endsOn: _day(2030, 3, 31),
  quantity: 1,
  boughtOn: _day(2026, 1, 10),
  broker: 'GoldenPi',
  secured: false,
);

ExampleBond bank() => ExampleBond(
  id: 'bank',
  company: 'Example Bank Limited',
  isin: 'INE000V04444',
  agency: 'CRISIL',
  rating: 'AA+',
  coupon: 875,
  faceValue: 100000,
  cycle: PayoutCycle.annual,
  type: IssuerType.corporateBond,
  startedOn: _day(2024, 8, 20),
  creditDay: 20,
  quantity: 1,
  boughtOn: _day(2026, 1, 10),
  broker: 'Grip',
  secured: false,
  missed: 99,
);

ExampleBond old() => ExampleBond(
  id: 'old',
  company: 'Example Old Limited',
  isin: 'INE000V01238',
  agency: 'CARE',
  rating: 'A+',
  coupon: 900,
  faceValue: 1000,
  cycle: PayoutCycle.annual,
  type: IssuerType.ncd,
  endsOn: _day(2026, 11, 30),
  creditDay: 30,
  quantity: 1,
  boughtOn: _day(2026, 1, 10),
  broker: 'GoldenPi',
  missed: 99,
);

List<ExampleBond> fiveHeld() => [
  housing(),
  cement(),
  roads(),
  steel(),
  energy(),
];

typedef ExampleGoal = ({
  String name,
  DateTime from,
  DateTime to,
  GoalState state,
});

/// A store in the memory, with the answers of contract 0.10.0.
class FakePortfolio implements PortfolioRepository {
  FakePortfolio([List<ExampleBond>? bonds]) : bonds = bonds ?? fiveHeld();

  final List<ExampleBond> bonds;
  final Map<String, ExampleGoal> goals = {
    'g1': (
      name: 'Child Education Fund',
      from: month(2026, 7),
      to: month(2028, 10),
      state: GoalState.behind,
    ),
    'g2': (
      name: 'Family Vacation 2027',
      from: month(2026, 11),
      to: month(2027, 12),
      state: GoalState.onTrack,
    ),
    'g3': (
      name: 'Emergency Fund',
      from: month(2026, 1),
      to: month(2026, 6),
      state: GoalState.completed,
    ),
  };

  /// The next readings fail while this is true.
  bool broken = false;

  /// The next writings fail while this is true.
  bool full = false;

  /// The next writings are stored, but their answer is lost.
  bool lost = false;

  /// What the engine refuses in the next writings.
  Map<PayField, Refusal> refused = {};

  /// A reading or a writing waits for it.
  Completer<void>? wait;
  RefreshOutcome refreshed = const Refreshed(changed: false);
  final List<(String, DateTime, PaymentEntry, String)> sent = [];
  final List<(String, String, String)> linked = [];
  int _keys = 0;

  Future<void> _read() async {
    await wait?.future;
    if (broken) throw const PortfolioFault();
  }

  ExampleBond one(String id) => bonds.firstWhere((bond) => bond.id == id);

  @override
  Future<List<HeldBond>> holdings() async {
    await _read();
    final held = [for (final bond in bonds) bond.held(goals[bond.goal]?.name)];
    return [
      for (final state in BondState.values)
        ...held.where((bond) => bond.state == state),
    ];
  }

  @override
  Future<BondPage> bond(String id) async {
    await _read();
    final bond = one(id);
    final goal = goals[bond.goal];
    final lines = bond.lines;
    final over = bond.finishedOn != null;
    final coming = lines.where(
      (one) =>
          one.state == PayoutState.scheduled &&
          !one.day.isAfter(DateTime.utc(2027, 12, 30)),
    );
    int count(PayoutState state) =>
        lines.where((one) => one.state == state).length;
    final usual =
        bond.plan.where((one) => one.principalMinor == 0).firstOrNull ??
        bond.plan.firstOrNull;
    return BondPage(
      bond: bond.held(goal?.name),
      goal: goal == null
          ? null
          : (
              id: bond.goal!,
              name: goal.name,
              savedMinor: bond.investedMinor + bond.interestMinor,
              state: goal.state,
            ),
      receivedMinor: bond.receivedMinor,
      percentReturned: bond.receivedMinor / bond.investedMinor * 100,
      leftMinor: math.max(0, bond.investedMinor - bond.receivedMinor),
      xirrPercent: bond.xirr,
      fall: bond.fall,
      otherRatings: bond.others,
      eachPayout: over || usual == null
          ? null
          : (
              grossMinor: usual.grossMinor,
              tdsMinor: usual.tdsMinor,
              netMinor: usual.netMinor,
            ),
      nextPayouts: coming.length,
      nextInterestMinor: coming.fold(
        0,
        (sum, one) => sum + bond.plannedIn(one.month)!.netMinor,
      ),
      principalMinor: bond.principalMinor,
      quantity: bond.quantity,
      purchasedOn: bond.boughtOn,
      creditDay: bond.creditDay,
      listed: true,
      endsOn: bond.endsOn,
      counts: (
        received: count(PayoutState.paid),
        planned: bond.endsOn == null || over
            ? null
            : lines.length - count(PayoutState.notForMe),
        due: count(PayoutState.due),
        dueSince: lines
            .where((one) => one.state == PayoutState.due)
            .firstOrNull
            ?.day,
        pending: bond.endsOn == null || over
            ? null
            : count(PayoutState.scheduled),
      ),
      payouts: lines,
      factsOf: DateTime.utc(2026, 12, 28),
    );
  }

  @override
  Future<CashflowYear> cashflow(int year) async {
    await _read();
    final now = _index(today);
    final months = year == today.year
        ? [
            for (var at = now; at < now + 4; at++) _ofIndex(at),
            for (var at = now - 1; at >= year * 12; at--) _ofIndex(at),
          ]
        : [for (var at = 1; at <= 12; at++) month(year, at)];
    return CashflowYear(
      year: year,
      years: [for (var at = 2024; at <= 2030; at++) at],
      months: months,
      rows: [for (final bond in bonds) _row(bond, months)],
    );
  }

  CashflowRow _row(ExampleBond bond, List<DateTime> months) {
    final end = bond.finishedOn ?? bond.endsOn;
    return CashflowRow(
      bondId: bond.id,
      purchasedOn: bond.boughtOn,
      lastMonth: end == null ? null : _monthOf(end),
      cells: [for (final month in months) _cell(bond, month)],
    );
  }

  CashflowCell _cell(ExampleBond bond, DateTime month) {
    final line = bond.lines.where((one) => one.month == month).firstOrNull;
    final saved = bond.saved[month];
    return (
      month: month,
      kind: switch (line?.state) {
        null => CellKind.none,
        PayoutState.scheduled => CellKind.scheduled,
        PayoutState.due => CellKind.due,
        PayoutState.notForMe => CellKind.notForMe,
        PayoutState.paid => switch (saved) {
          EarlyExit() ||
          ReceivedPayment(type: PaymentType.maturity) => CellKind.matured,
          _ => CellKind.paid,
        },
      },
      day: line?.day,
      amountMinor: line?.amountMinor ?? 0,
      tdsMinor: switch (saved) {
        ReceivedPayment(:final tdsMinor) => tdsMinor,
        null when line != null => bond.plannedIn(month)!.tdsMinor,
        _ => 0,
      },
    );
  }

  @override
  Future<PaymentMonth> payment(String bondId, DateTime month) async {
    await _read();
    final bond = one(bondId);
    final lines = bond.lines;
    final line = lines.where((one) => one.month == month).firstOrNull;
    final next = lines
        .where(
          (one) =>
              one.month.isAfter(month) &&
              (one.state == PayoutState.due ||
                  one.state == PayoutState.scheduled),
        )
        .firstOrNull;
    return PaymentMonth(
      bondId: bondId,
      company: bond.company,
      isin: bond.isin,
      month: month,
      purchasedOn: bond.boughtOn,
      principalMinor: bond.principalMinor,
      cycle: bond.cycle,
      endsOn: bond.endsOn,
      planned: line == null ? null : bond.plannedIn(month),
      saved: bond.saved[month],
      isDue: line?.state == PayoutState.due,
      isFinished: bond.finishedOn != null,
      savedMonths: bond.saved.keys.toSet(),
      openDays: [
        for (final one in lines)
          if (!bond.saved.containsKey(one.month)) one.day,
      ],
      next: next == null ? null : bond.plannedIn(next.month),
      firstDue: lines
          .where((one) => one.state == PayoutState.due)
          .firstOrNull
          ?.month,
    );
  }

  @override
  Future<List<OpenGoal>> openGoals() async {
    await _read();
    return [
      for (final MapEntry(key: id, value: goal) in goals.entries)
        if (goal.state != GoalState.completed)
          (id: id, name: goal.name, from: goal.from, to: goal.to),
    ];
  }

  @override
  String newKey() => 'key-${++_keys}';

  @override
  Future<SaveOutcome> save(
    String bondId,
    DateTime month,
    PaymentEntry entry, {
    required String key,
  }) async {
    sent.add((bondId, month, entry, key));
    await wait?.future;
    if (full || refused.isNotEmpty) return PaymentNotSaved(refused);
    final bond = one(bondId);
    final asked = await payment(bondId, month);
    final place = switch (entry) {
      ExitEntry(:final exit) => asked.monthOfExit(exit.on),
      _ => month,
    };
    bond.saved[place] = switch (entry) {
      NotForMeEntry() => const NotForMe(),
      ExitEntry(:final exit) => exit,
      ReceivedEntry() => _received(entry, asked),
    };
    return lost ? const PaymentNotSaved() : const PaymentSaved();
  }

  ReceivedPayment _received(ReceivedEntry entry, PaymentMonth month) {
    final split = splitPayment(
      entry.amountMinor,
      month,
      type: entry.type,
      tds: entry.tdsApplied,
    );
    return ReceivedPayment(
      type: entry.type,
      amountMinor: entry.amountMinor,
      interestMinor: split.interestMinor,
      tdsMinor: split.tdsMinor,
      principalMinor: split.principalMinor,
      creditedOn: entry.creditedOn,
      remark: entry.remark,
      note: entry.note,
    );
  }

  @override
  Future<bool> linkGoal(
    String bondId,
    String goalId, {
    required String key,
  }) async {
    linked.add((bondId, goalId, key));
    await wait?.future;
    if (full) return false;
    one(bondId).goal = goalId;
    return true;
  }

  @override
  Future<RefreshOutcome> refresh(String bondId) async {
    await wait?.future;
    return refreshed;
  }
}
