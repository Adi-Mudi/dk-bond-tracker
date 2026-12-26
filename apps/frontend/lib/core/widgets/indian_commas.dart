import 'dart:math' as math;

import 'package:flutter/services.dart';

import 'package:app/core/utils/commas.dart';

/// Every field for an amount or a large number: the commas come by themselves.
class IndianCommas extends TextInputFormatter {
  const IndianCommas();

  static final _number = RegExp(r'^(-?)(\d*)(\.?\d*)$');

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) {
    final now = _withoutOuterSpaces(oldValue, newValue);
    final result = _pastedWrongCommas(oldValue, now)
        ? now
        : _grouped(_digitBesideComma(oldValue, now)) ?? now;
    return result.text == newValue.text
        ? newValue
        : result.copyWith(composing: TextRange.empty);
  }

  TextEditingValue? _grouped(TextEditingValue edited) {
    final parts = _number.firstMatch(edited.text.replaceAll(',', ''));
    if (parts == null) return null;
    final text = '${parts[1]}${indianGroups(parts[2]!)}${parts[3]}';
    int moved(int offset) => offset < 0
        ? offset
        : _after(text, _signs(edited.text.substring(0, offset)));
    final selection = edited.selection;
    return TextEditingValue(
      text: text,
      selection: selection.copyWith(
        baseOffset: moved(selection.baseOffset),
        extentOffset: moved(selection.extentOffset),
      ),
    );
  }

  int _signs(String text) => text.replaceAll(',', '').length;

  int _after(String text, int signs) {
    var offset = 0;
    for (var left = signs; left > 0; offset++) {
      if (text[offset] != ',') left--;
    }
    return offset;
  }

  /// "1500,50" and "2,0,00" stay as they are: the field tells the owner.
  bool _pastedWrongCommas(TextEditingValue old, TextEditingValue now) {
    if (_onlyDeleted(old.text, now.text)) return false;
    final pasted = _added(old, now).textInside(now.text);
    return pasted.length > 1 && withoutCommas(pasted).contains(',');
  }

  /// The place of the new signs; the whole text when that is not clear.
  TextRange _added(TextEditingValue old, TextEditingValue now) {
    final place = old.selection;
    final before = place.isValid ? place.textBefore(old.text) : '';
    final after = place.isValid ? place.textAfter(old.text) : '';
    final inPlace =
        now.text.length >= before.length + after.length &&
        now.text.startsWith(before) &&
        now.text.endsWith(after);
    return inPlace
        ? TextRange(start: before.length, end: now.text.length - after.length)
        : TextRange(start: 0, end: now.text.length);
  }

  TextEditingValue _withoutOuterSpaces(
    TextEditingValue old,
    TextEditingValue now,
  ) {
    final clean = _onlyDeleted(old.text, now.text)
        ? now
        : _trimmed(now, _added(old, now));
    return _trimmed(clean, TextRange(start: 0, end: clean.text.length));
  }

  TextEditingValue _trimmed(TextEditingValue value, TextRange part) {
    final text = part.textInside(value.text);
    final end = part.start + text.trimRight().length;
    final start = part.end - text.trimLeft().length;
    final tail = value.replaced(TextRange(start: end, end: part.end), '');
    return start < end
        ? tail.replaced(TextRange(start: part.start, end: start), '')
        : tail;
  }

  bool _onlyDeleted(String old, String now) {
    if (now.length > old.length) return false;
    var same = 0;
    while (same < now.length && now[same] == old[same]) {
      same++;
    }
    return old.endsWith(now.substring(same));
  }

  /// Deleting only a comma of a number deletes the digit beside it.
  TextEditingValue _digitBesideComma(
    TextEditingValue old,
    TextEditingValue now,
  ) {
    final at = now.selection.extentOffset;
    final onlyComma =
        old.selection.isCollapsed &&
        at >= 0 &&
        old.text.length == now.text.length + 1 &&
        old.text == now.text.replaceRange(at, at, ',');
    if (!onlyComma) return now;
    final back = old.selection.extentOffset > at;
    final from = back ? at - 1 : at;
    if (from < 0 || from >= now.text.length) return now;
    return TextEditingValue(
      text: now.text.replaceRange(from, from + 1, ''),
      selection: TextSelection.collapsed(offset: math.min(from, at)),
    );
  }
}
