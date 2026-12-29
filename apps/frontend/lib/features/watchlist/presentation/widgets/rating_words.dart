import 'package:intl/intl.dart';

import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/l10n/app_localizations.dart';

String monthWords(DateTime day) => DateFormat('MMM yyyy', 'en_US').format(day);

/// The same words for TalkBack: "AA minus" for "AA-", "October" for "Oct".
String spoken(String text) => text
    .replaceAllMapped(
      RegExp(r'\b([A-D]{1,3})([+-])'),
      (m) => '${m[1]} ${m[2] == '+' ? 'plus' : 'minus'}',
    )
    .replaceAllMapped(RegExp(r'\(([A-Z])([A-Z])\)'), (m) => ' ${m[1]} ${m[2]}')
    .replaceAllMapped(
      RegExp(r'\b([A-Z][a-z]{2}) (\d{4})\b'),
      (m) => switch (DateFormat('MMM yyyy', 'en_US').tryParse(m[0] ?? '')) {
        final day? => DateFormat('MMMM yyyy', 'en_US').format(day),
        null => m[0] ?? '',
      },
    )
    .replaceAll('  ', ' ');

extension RatingWords on AppLocalizations {
  String inMonth(String what, DateTime? on) =>
      on == null ? ratingNoDate(what) : ratingIn(what, monthWords(on));

  String monthOrNone(DateTime? on) =>
      on == null ? dateNotKnown : monthWords(on);

  String _title(RatingSignal one) {
    final who = agencyName(one.agency);
    final to = one.from == null ? one.to : null;
    return switch (one.kind) {
      SignalKind.lowered =>
        to == null ? agencyLowered(who) : agencyLoweredTo(who, to),
      SignalKind.raised =>
        to == null ? agencyRaised(who) : agencyRaisedTo(who, to),
      SignalKind.belowFirst =>
        one.first?.isFirst ?? true
            ? agencyBelowFirst(who)
            : agencyBelowKnown(who),
    };
  }

  String? _step(RatingSignal one) => switch ((one.from, one.to)) {
    (final from?, final to?) => inMonth(ratingStep(from, to), one.on),
    _ => null,
  };

  String? _firstRow(OldestRating? first) {
    if (first == null) return null;
    final what = inMonth(first.rating, first.on);
    return first.isFirst ? firstRatingWas(what) : firstKnownWas(what);
  }

  List<String> _rowsOfOne(RatingSignal one) => [
    if (_step(one) case final step?)
      step
    else if (one.kind != SignalKind.belowFirst)
      switch (one.on) {
        final on? => changeIn(monthWords(on)),
        null => dateNotKnown,
      },
    ?_firstRow(one.first),
  ];

  String _rowOfAgency(RatingSignal one) {
    final first = one.first;
    final to = one.to;
    final what = switch (one.kind) {
      SignalKind.belowFirst when first != null => switch (first.on) {
        final on? => belowRating(first.rating, monthWords(on)),
        null => belowRatingNoDate(first.rating),
      },
      SignalKind.belowFirst => null,
      _ when one.from != null => _step(one),
      SignalKind.lowered when to != null => inMonth(ratingStepTo(to), one.on),
      SignalKind.raised when to != null => inMonth(ratingStepUp(to), one.on),
      _ => monthOrNone(one.on),
    };
    final who = agencyName(one.agency);
    return what == null ? who : ofAgency(who, what);
  }

  /// Title and rows of the red or the green box; one agency gets more detail.
  (String, List<String>) ratingBox(List<RatingSignal> signals) {
    final one = signals.length == 1 ? signals.single : null;
    final count = signals.length;
    final title = one != null
        ? _title(one)
        : signals.any((s) => s.kind == SignalKind.lowered)
        ? agenciesLowered(count)
        : signals.any((s) => s.kind == SignalKind.belowFirst)
        ? agenciesBelowFirst(count)
        : agenciesRaised(count);
    return (
      title,
      one != null
          ? _rowsOfOne(one)
          : [for (final signal in signals) _rowOfAgency(signal)],
    );
  }
}
