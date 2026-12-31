final _shown = RegExp(
  '[^\\s\\p{C}\u115f\u1160\u2800\u3164\uffa0]',
  unicode: true,
);
final _letter = RegExp(r'[\p{L}\p{N}]', unicode: true);

/// The typed text, or nothing when no sign of it can be seen.
String? wordsOf(String typed) {
  final text = typed.trim();
  return _shown.hasMatch(text) ? text : null;
}

/// A name has a letter or a number, as the engine wants it too; without one
/// the box is as empty as with blanks.
String? nameOf(String typed) {
  final seen = _shown.allMatches(typed).map((sign) => sign[0]).join();
  return _letter.hasMatch(seen) ? typed.trim() : null;
}
