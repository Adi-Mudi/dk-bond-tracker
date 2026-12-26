import 'package:app/features/watchlist/domain/usecases/commas.dart';

enum QuantitySlip { notWhole, outOfRange }

final _whole = RegExp(r'^-?\d+$');
final _most = BigInt.from(10000000);

QuantitySlip? quantitySlip(String typed) {
  final text = withoutCommas(typed);
  if (text.isEmpty) return null;
  if (!_whole.hasMatch(text)) return QuantitySlip.notWhole;
  final units = BigInt.parse(text);
  return units < BigInt.one || units > _most ? QuantitySlip.outOfRange : null;
}

int? typedUnits(String typed) =>
    typed.trim().isEmpty || quantitySlip(typed) != null
    ? null
    : int.parse(withoutCommas(typed));
