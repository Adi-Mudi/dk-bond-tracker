import 'package:app/core/utils/commas.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/domain/usecases/typed_number.dart';
import 'package:app/features/watchlist/domain/usecases/typed_words.dart';

const _longestName = 120;
const _mostPaise = 100000000000;
const _lastDay = 31;
final _spaces = RegExp(r'\s+');
final _digits = RegExp(r'^\d+$');

/// Text typed into a box: a value, nothing (the box was emptied) or a slip.
typedef OwnTyped = ({bool ok, Object? value});

const OwnTyped _slip = (ok: false, value: null);

OwnTyped readOwn(Fact fact, String typed) {
  final text = typed.trim().replaceAll(_spaces, ' ');
  if (text.isEmpty) return (ok: true, value: null);
  return switch (fact) {
    Fact.company =>
      text.runes.length > _longestName
          ? _slip
          : (ok: true, value: nameOf(text)),
    Fact.coupon => _coupon(text),
    Fact.faceValue => _faceValue(text.replaceAll('₹', '').trim()),
    Fact.creditDay => _creditDay(text),
    _ => throw ArgumentError.value(fact, 'fact', 'is chosen, not typed'),
  };
}

OwnTyped _coupon(String text) {
  final number = TypedNumber.parse(text);
  if (number == null || number.minus || number.decimals.length > 4) {
    return _slip;
  }
  final value = double.parse('0${number.whole}.${number.decimals}0');
  return value > 100 ? _slip : (ok: true, value: value);
}

OwnTyped _faceValue(String text) {
  final paise = typedPaise(withoutCommas(text));
  return paise == null || paise > _mostPaise ? _slip : (ok: true, value: paise);
}

OwnTyped _creditDay(String text) {
  final day = _digits.hasMatch(text) ? int.tryParse(text) : null;
  return day == null || day < 1 || day > _lastDay
      ? _slip
      : (ok: true, value: day);
}

/// What the websites say about a fact, in the type of the own value.
Object? siteValue(Fact fact, BondFacts site) => switch (fact) {
  Fact.company => site.company,
  Fact.rating =>
    site.rating != null
        ? (grade: site.rating, agency: site.agency)
        : (site.unrated ?? false)
        ? (grade: null, agency: null)
        : null,
  Fact.coupon => site.couponPercent,
  Fact.faceValue => site.faceValueMinor,
  Fact.payoutCycle => site.payoutCycle,
  Fact.issuerType => site.issuerType,
  Fact.listingStatus => site.listingStatus,
  Fact.maturityDate =>
    site.maturityDate != null
        ? (day: dayOnly(site.maturityDate!))
        : site.noEndDate
        ? (day: null)
        : null,
  Fact.creditDay => site.creditDay,
  Fact.secured => site.secured,
};

DateTime dayOnly(DateTime day) => DateTime.utc(day.year, day.month, day.day);

/// The own values after a change; the value of the websites is no own value.
OwnValues withOwn(OwnValues own, BondFacts site, Fact fact, Object? value) =>
    own.put(fact, value == siteValue(fact, site) ? null : value);
