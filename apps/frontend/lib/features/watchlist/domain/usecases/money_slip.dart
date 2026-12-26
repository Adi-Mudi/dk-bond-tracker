import 'package:app/features/watchlist/domain/usecases/commas.dart';
import 'package:app/features/watchlist/domain/usecases/typed_number.dart';

enum MoneySlip { notNumber, notAboveZero, tooManyDecimals, tooLarge }

/// The most paise the contract takes (Money.amountMinor).
final _mostPaise = BigInt.from(9007199254740991);

MoneySlip? moneySlip(String typed) {
  if (typed.trim().isEmpty) return null;
  final number = TypedNumber.parse(withoutCommas(typed));
  if (number == null) return MoneySlip.notNumber;
  if (number.minus || number.isZero) return MoneySlip.notAboveZero;
  if (number.decimals.length > 2) return MoneySlip.tooManyDecimals;
  return _paise(number) > _mostPaise ? MoneySlip.tooLarge : null;
}

int? typedPaise(String typed) =>
    typed.trim().isEmpty || moneySlip(typed) != null
    ? null
    : _paise(TypedNumber.parse(withoutCommas(typed))!).toInt();

BigInt _paise(TypedNumber number) =>
    BigInt.parse(number.whole + number.decimals.padRight(2, '0'));

/// "0.0" can still become "0.05".
bool moneyUnfinished(String typed) {
  if (typed.trim() == '.' || commasUnfinished(typed)) return true;
  final number = TypedNumber.parse(withoutCommas(typed));
  return number != null &&
      !number.minus &&
      number.isZero &&
      number.decimals.length < 2;
}
