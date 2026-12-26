import 'package:app/features/watchlist/domain/usecases/typed_number.dart';

enum PercentSlip { notNumber, outOfRange, tooManyDecimals }

PercentSlip? percentSlip(String typed) {
  if (typed.trim().isEmpty) return null;
  final number = TypedNumber.parse(typed);
  if (number == null) return PercentSlip.notNumber;
  final value = double.parse('0${number.whole}.${number.decimals}0');
  if (number.minus || value > 100) return PercentSlip.outOfRange;
  return number.decimals.length > 2 ? PercentSlip.tooManyDecimals : null;
}

bool percentUnfinished(String typed) => typed.trim() == '.';
