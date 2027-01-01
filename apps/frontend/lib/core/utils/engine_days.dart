/// Days and months as the contract writes them: 2026-12-15 and 2026-12.
library;

const _india = Duration(hours: 5, minutes: 30);

DateTime dayFrom(String text) => DateTime.parse('${text}T00:00:00Z');

DateTime? dayOrNull(String? text) => text == null ? null : dayFrom(text);

/// The first day of the month.
DateTime monthFrom(String text) => dayFrom('$text-01');

/// The day it was in India at a moment like 2026-12-28T20:00:00Z.
DateTime? indiaDayAt(String? moment) {
  final at = DateTime.tryParse(moment ?? '')?.toUtc().add(_india);
  return at == null ? null : DateTime.utc(at.year, at.month, at.day);
}

String dayText(DateTime day) =>
    '${monthText(day)}-${'${day.day}'.padLeft(2, '0')}';

String monthText(DateTime day) =>
    '${'${day.year}'.padLeft(4, '0')}-${'${day.month}'.padLeft(2, '0')}';
