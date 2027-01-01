import 'package:app/core/utils/formats.dart';
import 'package:app/features/goals/domain/entities/goal.dart';

/// The boxes, in the order of the form.
enum GoalBox { name, start, end, amount }

enum GoalSlip {
  needed,
  endBeforeStart,
  notNumber,
  notAboveZero,
  tooManyDecimals,
  tooLarge,
}

final _signs = RegExp(r'[,\s₹]');
final _number = RegExp(r'^-?\d*\.?\d*$');
final _digit = RegExp(r'\d');
final _letterOrNumber = RegExp(r'[\p{L}\p{N}]', unicode: true);

/// The target of the longest goal (61 years) still fits the contract's money.
const _mostPaise = 9007199254740991 ~/ (61 * 12);

/// What stands in the form now; kept until it is saved or cancelled.
class GoalDraft {
  const GoalDraft({
    this.name = '',
    this.startMonth,
    this.startYear,
    this.endMonth,
    this.endYear,
    this.amount = '',
  });

  GoalDraft.of(Goal goal)
    : this(
        name: goal.name,
        startMonth: goal.start.month,
        startYear: goal.start.year,
        endMonth: goal.end.month,
        endYear: goal.end.year,
        amount: typedRupees(goal.monthly),
      );

  static const longestName = 120;
  static const firstYear = 2000;
  static const lastYear = 2060;

  final String name;
  final int? startMonth;
  final int? startYear;
  final int? endMonth;
  final int? endYear;
  final String amount;

  GoalDraft copyWith({
    String? name,
    int? startMonth,
    int? startYear,
    int? endMonth,
    int? endYear,
    String? amount,
  }) => GoalDraft(
    name: name ?? this.name,
    startMonth: startMonth ?? this.startMonth,
    startYear: startYear ?? this.startYear,
    endMonth: endMonth ?? this.endMonth,
    endYear: endYear ?? this.endYear,
    amount: amount ?? this.amount,
  );

  bool get isEmpty =>
      name.isEmpty &&
      startMonth == null &&
      startYear == null &&
      endMonth == null &&
      endYear == null &&
      amount.isEmpty;

  GoalMonth? get start => _month(startYear, startMonth);
  GoalMonth? get end => _month(endYear, endMonth);

  static GoalMonth? _month(int? year, int? month) =>
      year == null || month == null ? null : GoalMonth.of(year, month);

  bool get _inOrder => switch ((start, end)) {
    (final from?, final to?) => to.index > from.index,
    _ => false,
  };

  String get _typed => amount.replaceAll(_signs, '');

  /// What is wrong in each box; an empty map can be saved.
  Map<GoalBox, GoalSlip> get slips => {
    // A name of signs only is no name.
    if (!_letterOrNumber.hasMatch(name)) GoalBox.name: GoalSlip.needed,
    if (start == null) GoalBox.start: GoalSlip.needed,
    if (end == null)
      GoalBox.end: GoalSlip.needed
    else if (start != null && !_inOrder)
      GoalBox.end: GoalSlip.endBeforeStart,
    GoalBox.amount: ?_amountSlip,
  };

  GoalSlip? get _amountSlip {
    final text = _typed;
    if (text.isEmpty) return GoalSlip.needed;
    if (!_number.hasMatch(text) || !_digit.hasMatch(text)) {
      return GoalSlip.notNumber;
    }
    final paise = _paise(text);
    if (text.startsWith('-') || !RegExp('[1-9]').hasMatch(text)) {
      return GoalSlip.notAboveZero;
    }
    if (paise == null) return GoalSlip.tooManyDecimals;
    return paise > BigInt.from(_mostPaise) ? GoalSlip.tooLarge : null;
  }

  /// Null with more than two decimals.
  static BigInt? _paise(String text) {
    final parts = text.split('.');
    final cents = parts.length > 1 ? parts[1] : '';
    if (cents.length > 2) return null;
    return BigInt.parse('0${parts[0].replaceFirst('-', '')}') *
            BigInt.from(100) +
        BigInt.parse(cents.padRight(2, '0'));
  }

  int? get monthly => _amountSlip == null ? _paise(_typed)!.toInt() : null;

  /// Null until both months are chosen in the right order.
  int? get totalMonths => _inOrder ? end!.index - start!.index + 1 : null;

  int? get target => switch ((totalMonths, monthly)) {
    (final months?, final paise?) => months * paise,
    _ => null,
  };

  GoalInput? get input => slips.isEmpty
      ? GoalInput(
          name: name.trim(),
          start: start!,
          end: end!,
          monthly: monthly!,
        )
      : null;
}
