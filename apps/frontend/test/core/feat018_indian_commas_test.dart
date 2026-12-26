import 'package:app/core/widgets/indian_commas.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/domain/usecases/quantity_slip.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

/// The cursor is the sign "|"; a selection stands between two of them.
TextEditingValue at(String marked) {
  final first = marked.indexOf('|'), last = marked.lastIndexOf('|');
  return TextEditingValue(
    text: marked.replaceAll('|', ''),
    selection: TextSelection(
      baseOffset: first,
      extentOffset: last == first ? first : last - 1,
    ),
  );
}

String shown(TextEditingValue value) => value.text.replaceRange(
  value.selection.extentOffset,
  value.selection.extentOffset,
  '|',
);

String put(String before, String text) {
  final old = at(before);
  final end = old.selection.start + text.length;
  return shown(
    const IndianCommas().formatEditUpdate(
      old,
      TextEditingValue(
        text:
            old.selection.textBefore(old.text) +
            text +
            old.selection.textAfter(old.text),
        selection: TextSelection.collapsed(offset: end),
      ),
    ),
  );
}

String erase(String before, {bool ahead = false}) {
  final old = at(before);
  final from = ahead ? old.selection.start : old.selection.start - 1;
  return shown(
    const IndianCommas().formatEditUpdate(
      old,
      TextEditingValue(
        text: old.text.replaceRange(from, from + 1, ''),
        selection: TextSelection.collapsed(offset: from),
      ),
    ),
  );
}

void main() {
  test('FEAT-018 TC-10: commas appear while the owner types', () {
    var now = '|';
    for (final (sign, want) in [
      ('2', '2|'), ('0', '20|'), ('0', '200|'), ('0', '2,000|'), //
      ('0', '20,000|'), ('0', '2,00,000|'), ('0', '20,00,000|'), //
      ('0', '2,00,00,000|'), ('.', '2,00,00,000.|'), ('5', '2,00,00,000.5|'),
      ('0', '2,00,00,000.50|'),
    ]) {
      now = put(now, sign);
      expect(now, want);
    }
  });

  test('FEAT-018 TC-11: the cursor stays at its digit in the middle', () {
    for (final (before, sign, want) in [
      ('2|,00,000', '5', '25|,00,000'),
      ('2,0|0,000', '7', '20,7|0,000'),
      ('|2,00,000', '1', '1|2,00,000'),
      ('2,00,000|.50', '1', '20,00,001|.50'),
      ('2,00,000.|50', '1', '2,00,000.1|50'),
      ('2,|00|,000', '9', '29|,000'),
      ('|2,00,000|', '7', '7|'),
      ('2,00|,000', ',', '2,00|,000'),
    ]) {
      expect(put(before, sign), want, reason: '$before + $sign');
    }
    for (final (before, want) in [
      ('2,00,000|', '20,000|'),
      ('25|,00,000', '2|,00,000'),
      ('1|,000', '|000'),
      ('2,|00,000', '|00000'),
      ('2,00,|000', '20|,000'),
    ]) {
      expect(erase(before), want, reason: 'backspace $before');
    }
    expect(erase('2|,00,000', ahead: true), '2|0,000');
    expect(erase('2,0|0,000', ahead: true), '20|,000');
  });

  test('FEAT-018 TC-18: typing and deleting never lose a digit', () {
    const digits = '9007199254';
    var now = '|';
    for (var end = 1; end <= digits.length; end++) {
      now = put(now, digits[end - 1]);
      expect(now.replaceAll(RegExp('[,|]'), ''), digits.substring(0, end));
    }
    expect(now, '9,00,71,99,254|');
    for (var end = digits.length - 1; end >= 0; end--) {
      now = erase(now);
      expect(now.replaceAll(RegExp('[,|]'), ''), digits.substring(0, end));
      expect(now.endsWith('|'), isTrue);
    }
  });

  test('FEAT-018 TC-12: a pasted number gets Indian commas', () {
    for (final (before, text, want) in [
      ('|', '200,000', '2,00,000|'),
      ('|', '200000', '2,00,000|'),
      ('|', '2,00,000', '2,00,000|'),
      ('|', '1,234,567.89', '12,34,567.89|'),
      ('|2|', '2,00,000', '2,00,000|'),
      ('5|', '1,000', '51,000|'),
      ('2,00|,000', '11', '2,00,11|,000'),
      ('|', '-2000', '-2,000|'),
      ('|', '0005000', '0005,000|'),
    ]) {
      expect(put(before, text), want, reason: '$before + $text');
    }
    for (final wrong in ['2,0,00', '1500,50', 'abc', '₹ 2,00,000', '1.2.3']) {
      expect(put('|', wrong), '$wrong|');
    }
  });

  test('FEAT-018 TC-19: outer spaces of a pasted number go away', () {
    for (final (before, text, want) in [
      ('|', ' 2,00,000 ', '2,00,000|'),
      ('|', '\u00a0200,000\n', '2,00,000|'),
      ('5|', ' 1,000 ', '51,000|'),
      ('|2,000', ' 1 ', '1|2,000'),
      ('2,000|', ' ', '2,000|'),
      ('|', '  ', '|'),
      ('|', ' 1500,50 ', '1500,50|'),
      ('|', ' abc ', 'abc|'),
      ('|', '1 500', '1 500|'),
    ]) {
      expect(put(before, text), want, reason: '"$before" + "$text"');
    }
    expect(erase('1| 500'), '|500');
  });

  test('FEAT-018 TC-20: zeros in front leave the commas alone', () {
    for (final (before, sign, want) in [
      ('|1,00,000', '0', '0|1,00,000'),
      ('0|1,00,000', '0', '00|1,00,000'),
      ('|1,00,000.50', '0', '0|1,00,000.50'),
      ('0|', '0', '00|'),
      ('|', '01,00,000', '01,00,000|'),
    ]) {
      expect(put(before, sign), want, reason: '$before + $sign');
    }
    expect(erase('0|1,00,000'), '|1,00,000');
    expect(moneySlip('01,00,000'), isNull);
    expect(typedPaise('01,00,000'), 10000000);
    expect(typedUnits('01,000'), 1000);
    expect(moneySlip('0,100'), MoneySlip.notNumber);
  });

  test('FEAT-018 TC-21: the keyboard keeps its open word, if still true', () {
    TextRange open(String before, String now) => const IndianCommas()
        .formatEditUpdate(
          at(before),
          at(now).copyWith(composing: TextRange(start: 0, end: now.length - 1)),
        )
        .composing;
    expect(open('20|', '200|'), const TextRange(start: 0, end: 3));
    expect(open('200|', '2000|'), TextRange.empty);
    expect(open('20|', '20 |'), TextRange.empty);
  });
}
