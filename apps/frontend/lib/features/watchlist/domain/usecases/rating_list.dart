import 'package:app/features/watchlist/domain/entities/rating_facts.dart';

const _shown = 3;
const _letters = ['AAA', 'AA', 'A', 'BBB', 'BB', 'B', 'CCC', 'CC', 'C', 'D'];

/// The grades an owner can choose, the best first.
final List<String> gradeNames = [
  for (final word in _letters)
    if (word == 'AAA' || word == 'D')
      word
    else
      for (final sign in ['+', '', '-']) '$word$sign',
];
final _form = RegExp(r'^([A-D]+)([+-]?)(\([A-Z]+\))?$');

/// 0 for the best grade, higher for a weaker one; null for an unknown word.
int? weaknessOf(String rating) {
  final parts = _form.firstMatch(rating.replaceAll(' ', ''));
  final grade = _letters.indexOf(parts?[1] ?? '');
  if (grade < 0) return null;
  final step = switch (parts?[2]) {
    '+' => 0,
    '-' => 2,
    _ => 1,
  };
  return grade * 3 + step;
}

/// BB+: from here on a rating is a high risk.
final int firstHighRisk = weaknessOf('BB+')!;

/// The ratings that stand on the form: the three newest, and a fourth one when
/// the weakest of all is weaker than [shown] and not among them.
List<AgencyRating> ratingsOnForm(List<AgencyRating> all, String? shown) {
  final newest = all.take(_shown).toList();
  final limit = shown == null ? null : weaknessOf(shown);
  if (limit == null) return newest;
  AgencyRating? weakest;
  var worst = limit;
  for (final one in all) {
    final weakness = weaknessOf(one.rating);
    if (weakness != null && weakness > worst) {
      worst = weakness;
      weakest = one;
    }
  }
  return [...newest, if (weakest != null && !newest.contains(weakest)) weakest];
}
