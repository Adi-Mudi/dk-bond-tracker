final _form = RegExp(r'^(-?)(\d*)\.?(\d*)$');
final _digit = RegExp(r'\d');
final _onlyZeros = RegExp(r'^0*$');

class TypedNumber {
  const TypedNumber._(this.minus, this.whole, this.decimals);

  final bool minus;
  final String whole;
  final String decimals;

  bool get isZero =>
      _onlyZeros.hasMatch(whole) && _onlyZeros.hasMatch(decimals);

  static TypedNumber? parse(String typed) {
    final text = typed.trim();
    final parts = _form.firstMatch(text);
    if (parts == null || !_digit.hasMatch(text)) return null;
    return TypedNumber._(parts[1]!.isNotEmpty, parts[2]!, parts[3]!);
  }
}
