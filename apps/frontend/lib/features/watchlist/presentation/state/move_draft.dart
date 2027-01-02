import 'package:flutter/widgets.dart';

import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/domain/usecases/move_checks.dart';
import 'package:app/features/watchlist/domain/usecases/payout_lines.dart';
import 'package:app/features/watchlist/domain/usecases/quantity_slip.dart';
import 'package:app/features/watchlist/domain/usecases/typed_words.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';

/// What is wrong with a box of the form.
enum BoxSlip {
  needed,
  quantityNotWhole,
  quantityOutOfRange,
  amountNotNumber,
  amountNotAboveZero,
  amountTooManyDecimals,
  amountAboveMaximum,
  dayInFuture,
  dayTooEarly,
  bondEnded,
  creditDay,

  /// Only the engine says so.
  refused,
}

/// What runs for a move; only one thing at a time.
enum MoveStage { ready, reading, moving }

/// What the old payouts depend on: another day, quantity or credit day makes a
/// new list.
typedef PayoutQuestion = ({DateTime boughtOn, int quantity, int? creditDay});

/// Everything the owner typed for the move of one entry. It stays until the
/// bond is moved or the app is closed (FEAT-033, §9 point 9).
class MoveDraft extends ChangeNotifier {
  MoveDraft(this.bond) {
    for (final MapEntry(key: box, value: field) in _fields.entries) {
      field.text.addListener(() => _typed(box));
      field.focus.addListener(() => _left(box));
    }
    day.addListener(() => _left(MoveBox.boughtOn));
  }

  /// The maximum until the engine told its own (§9 point 4).
  static const _maximum = 10500000;

  final quantity = TypedField();
  final amount = TypedField();
  final broker = TypedField();
  final creditDay = TypedField();

  /// The cursor of the box that opens the calendar.
  final day = FocusNode();

  late final _fields = {
    MoveBox.quantity: quantity,
    MoveBox.amount: amount,
    MoveBox.broker: broker,
    MoveBox.creditDay: creditDay,
  };
  final _texts = <MoveBox, String>{};

  /// The entry with its newest facts.
  SavedBond bond;
  DateTime? _boughtOn;
  var _maximumMinor = _maximum;
  var _isAbove = false;
  var _isCut = false;
  var _editsDay = false;
  var _isTried = false;
  final _seen = <MoveBox>{};
  final _refused = <MoveBox>{};
  List<OpenGoal>? _goals;
  OpenGoal? _goal;
  String? _newGoal;
  String? _closedGoal;
  var _isGoalLost = false;
  var _lines = const <PayoutLine>[];
  PayoutQuestion? _question;
  var _stage = MoveStage.ready;
  MoveOutcome? _failure;

  /// The last move that was sent and its key. A repeat has the same key.
  ({BondMove move, String key})? sent;

  /// The last answer never came: the bond may be moved already.
  var isUnanswered = false;

  BondFacts get facts => bond.own.over(bond.site);

  DateTime? get boughtOn => _boughtOn;
  int get maximumMinor => _maximumMinor;

  /// The last sign of the amount was not taken, or the engine says so.
  bool get isAbove => _isAbove;

  /// Something after 60 characters was cut from the broker.
  bool get isCut => _isCut;
  bool get editsDay => _editsDay;
  List<OpenGoal> get goals => _goals ?? const [];
  OpenGoal? get goal => _goal;

  /// A goal of this name was chosen and is closed now.
  String? get closedGoal => _closedGoal;
  List<PayoutLine> get lines => _lines;
  MoveStage get stage => _stage;
  MoveOutcome? get failure => _failure;

  FocusNode focusOf(MoveBox box) => _fields[box]?.focus ?? day;

  void _typed(MoveBox box) {
    final text = _fields[box]!.text.text;
    if (_texts[box] == text) return;
    _texts[box] = text;
    _refused.remove(box);
    if (box == MoveBox.amount) _isAbove = false;
    notifyListeners();
  }

  void _left(MoveBox box) {
    if (!focusOf(box).hasFocus) _seen.add(box);
    notifyListeners();
  }

  void _change(VoidCallback change) {
    change();
    notifyListeners();
  }

  void buy(DateTime on) => _change(() {
    _boughtOn = on;
    _seen.add(MoveBox.boughtOn);
    _refused.remove(MoveBox.boughtOn);
  });

  void above() => _change(() => _isAbove = true);

  void cut({required bool isCut}) {
    if (isCut != _isCut) _change(() => _isCut = isCut);
  }

  /// The pencil: the box starts with the day that counts.
  void editDay() => _change(() {
    _editsDay = true;
    creditDay.text.text = '${facts.creditDay ?? ''}';
  });

  /// Back to the day of the websites, or to no day.
  void useWebsiteDay() => _change(() {
    final website = bond.site.creditDay;
    if (website == facts.creditDay) {
      _editsDay = false;
      creditDay.text.clear();
    } else {
      creditDay.text.text = '${website ?? ''}';
    }
  });

  void choose(OpenGoal? goal) => _change(() {
    _goal = goal;
    _newGoal = null;
    _closedGoal = null;
    _isGoalLost = false;
  });

  /// A goal that was made for this move; the next reading knows its name.
  void chooseNew(String id) => _change(() {
    _newGoal = id;
    _closedGoal = null;
    _isGoalLost = false;
  });

  /// The newest open goals. A chosen one that is closed now is taken out.
  void offer(List<OpenGoal> goals) => _change(() {
    final id = _newGoal ?? _goal?.id;
    final found = goals.where((goal) => goal.id == id).firstOrNull;
    if (_goal case final old? when found == null && _newGoal == null) {
      _closedGoal = old.name;
    }
    if (found == null && _newGoal != null) _isGoalLost = true;
    _goals = goals;
    _goal = found;
    _newGoal = null;
  });

  /// True once after a goal that was made for this move is not open any more.
  /// The page has no words for it: the owner sees the empty box of the goal.
  bool takeLostGoal() {
    final isLost = _isGoalLost;
    _isGoalLost = false;
    return isLost;
  }

  bool get hasGoal => _goal != null || _newGoal != null;

  /// What is wrong with a box now, seen by the owner or not.
  BoxSlip? slipOf(MoveBox box, DateTime today) {
    if (_refused.contains(box)) return BoxSlip.refused;
    return switch (box) {
      MoveBox.quantity => switch (quantitySlip(quantity.text.text)) {
        QuantitySlip.notWhole => BoxSlip.quantityNotWhole,
        QuantitySlip.outOfRange => BoxSlip.quantityOutOfRange,
        null => typedUnits(quantity.text.text) == null ? BoxSlip.needed : null,
      },
      MoveBox.amount => switch (moneySlip(amount.text.text)) {
        _ when aboveMaximum(amount.text.text, _maximumMinor) =>
          BoxSlip.amountAboveMaximum,
        MoneySlip.notNumber => BoxSlip.amountNotNumber,
        MoneySlip.notAboveZero => BoxSlip.amountNotAboveZero,
        MoneySlip.tooManyDecimals => BoxSlip.amountTooManyDecimals,
        MoneySlip.tooLarge => BoxSlip.amountAboveMaximum,
        null => typedPaise(amount.text.text) == null ? BoxSlip.needed : null,
      },
      MoveBox.boughtOn => switch (_boughtOn) {
        final day? => switch (purchaseDaySlip(
          day,
          today: today,
          end: facts.maturityDate,
        )) {
          DaySlip.inFuture => BoxSlip.dayInFuture,
          DaySlip.tooEarly => BoxSlip.dayTooEarly,
          DaySlip.afterEnd => BoxSlip.bondEnded,
          null => null,
        },
        null => BoxSlip.needed,
      },
      MoveBox.broker =>
        wordsOf(broker.text.text) == null ? BoxSlip.needed : null,
      MoveBox.creditDay =>
        _editsDay && creditDayWrong(creditDay.text.text)
            ? BoxSlip.creditDay
            : null,
    };
  }

  /// Under a box that was left stands what is wrong; "Needed" comes only with
  /// the tap on the button.
  BoxSlip? shownSlip(MoveBox box, DateTime today) {
    final slip = slipOf(box, today);
    if (_isTried || slip == BoxSlip.refused) return slip;
    return _seen.contains(box) && slip != BoxSlip.needed ? slip : null;
  }

  Map<MoveBox, BoxSlip> slips(DateTime today) => {
    for (final box in MoveBox.values) box: ?slipOf(box, today),
  };

  /// What stands on top of the form after a tap on its button.
  Map<MoveBox, BoxSlip> shownSlips(DateTime today) => _isTried
      ? slips(today)
      : {for (final box in _refused) box: BoxSlip.refused};

  void tried() => _change(() {
    _isTried = true;
    _failure = null;
  });

  void run(MoveStage stage) => _change(() => _stage = stage);

  void dismiss() => _change(() => _failure = null);

  PayoutQuestion get question => (
    boughtOn: _boughtOn!,
    quantity: typedUnits(quantity.text.text)!,
    creditDay: ownDay,
  );

  /// A day that the owner typed here and that is not the one that counts.
  int? get ownDay {
    final typed = _editsDay ? typedCreditDay(creditDay.text.text) : null;
    return typed == facts.creditDay ? null : typed;
  }

  /// All of the principal, for the parts of a payout.
  int get principalMinor =>
      (facts.faceValueMinor ?? 0) * (typedUnits(quantity.text.text) ?? 0);

  void list(OldPayouts answer, PayoutQuestion question) => _change(() {
    _maximumMinor = answer.maximumMinor;
    _lines = keptLines(
      _question == question ? _lines : const [],
      answer.payouts,
    );
    _question = question;
  });

  /// The principal that the bond still has at each line.
  List<int> get _lefts {
    final told = _lines.lastOrNull?.plan.principalMinor ?? 0;
    return leftAt(_lines, told > 0 ? told : principalMinor);
  }

  LineSays saysOf(PayoutLine line) => line.saysOf(_lefts[_lines.indexOf(line)]);

  /// The first line that cannot be stored; below 0 when all can.
  int get firstNotReady {
    final lefts = _lefts;
    return _lines.indexed
            .where((one) => one.$2.saysOf(lefts[one.$1]) is SaysNotReady)
            .firstOrNull
            ?.$1 ??
        -1;
  }

  void put(int at, PayoutLine line) => _change(
    () => _lines = [
      for (final (place, one) in _lines.indexed) place == at ? line : one,
    ],
  );

  bool get hasTick => _lines.any((line) => line.isOn);

  void tickAll({required bool on}) =>
      _change(() => _lines = [for (final line in _lines) line.ticked(on: on)]);

  BondMove get move => BondMove(
    quantity: typedUnits(quantity.text.text)!,
    investedMinor: typedPaise(amount.text.text)!,
    boughtOn: _boughtOn!,
    brokerRef: broker.text.text.trim(),
    goalId: _goal?.id,
    creditDay: ownDay,
    payouts: [
      for (final (place, left) in _lefts.indexed)
        if (_isSent(_lines[place])) _answer(_lines[place], left),
    ],
  );

  List<PayoutLine> get _sentLines => [
    for (final line in _lines)
      if (_isSent(line)) line,
  ];

  bool _isSent(PayoutLine line) => line.isOn || line.isSellers;

  PayoutAnswer _answer(PayoutLine line, int left) => line.isSellers
      ? PayoutAnswer.ofTheSeller(line.plan.month)
      : PayoutAnswer(
          line.plan.month,
          amountMinor: line.amountMinor!,
          fit: fitOf(line.amountMinor!, line.plan, left)!,
        );

  /// The engine did not store the move. Nothing that was typed goes.
  void fail(MoveOutcome why) => _change(() {
    _failure = why;
    if (why is MoveAboveMaximum) _isAbove = true;
    if (why is! MoveWrong) return;
    _refused.addAll(why.boxes);
    final wrong = {
      for (final (place, line) in _sentLines.indexed)
        if (why.lines.contains(place)) line.plan.month,
    };
    _lines = [
      for (final line in _lines)
        wrong.contains(line.plan.month) ? line.refused() : line,
    ];
  });

  @override
  void dispose() {
    day.dispose();
    for (final field in _fields.values) {
      field.dispose();
    }
    super.dispose();
  }
}
