import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';

/// The website behind a fact and the day it last said so (DS-06).
class FactSource {
  const FactSource(this.website, this.day);

  /// The code of the website.
  final String website;
  final DateTime? day;
}

class FactSources {
  const FactSources({
    this.facts = const {},
    this.ratings = const [],
    this.fetchedOn,
  });

  static const none = FactSources();

  final Map<Fact, FactSource> facts;
  final List<(Agency, FactSource)> ratings;
  final DateTime? fetchedOn;

  /// How many different websites the facts come from.
  int get websites => {
    for (final source in facts.values) source.website,
    for (final (_, source) in ratings) source.website,
  }.length;

  bool isOlder(FactSource source) =>
      source.day != null &&
      fetchedOn != null &&
      _day(source.day!).isBefore(_day(fetchedOn!));

  /// Only the date counts, not the time zone it was read in.
  static DateTime _day(DateTime day) =>
      DateTime.utc(day.year, day.month, day.day);
}
