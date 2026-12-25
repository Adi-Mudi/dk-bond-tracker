import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';

enum FixKind { lookAlike, swapped, extra, missing, inText }

typedef SignChange = ({int place, String typed, String meant});

typedef IsinFix = ({String isin, FixKind kind, List<SignChange> changes});

const _groups = ['1IL', '0O', '5S', '8B', '2Z', '6G'];
const _signs = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const _mostFixes = 4;
const _mostGuesses = 3;
const _firstOpen = 2;
final _plain = RegExp(r'^[A-Z0-9]+$');

List<IsinFix> isinFixes(String typed, BondCompanies companies) {
  final plain = _plain.hasMatch(typed);
  if (plain && typed.length == isinLength) return _sameLength(typed, companies);
  final shorter = plain && typed.length == isinLength + 1
      ? _guesses(_withoutOne(typed), typed, companies)
      : const <IsinFix>[];
  if (shorter.isNotEmpty) return shorter;
  final inside = isinInText(typed);
  return [
    if (inside != null) (isin: inside, kind: FixKind.inText, changes: const []),
  ];
}

List<IsinFix> missingFixes(String typed, BondCompanies companies) =>
    _plain.hasMatch(typed) && typed.length == isinLength - 1
    ? _guesses(
        _withOneMore(typed).where((fix) => fix.isin.startsWith('INE')),
        typed,
        companies,
      )
    : const [];

List<IsinFix> _sameLength(String typed, BondCompanies companies) {
  bool fits(IsinFix fix) =>
      fix.isin != typed &&
      isValidIsin(fix.isin) &&
      companies.hasShapeOfBond(fix.isin);
  final singles = _lookAlikes(typed).toList();
  if (isValidIsin(typed) && companies.knows(typed)) {
    return _distinct(singles.where(fits));
  }
  final near = _distinct([...singles, ..._swaps(typed)].where(fits));
  final all = near.any((fix) => fix.isin.startsWith('INE'))
      ? near
      : _distinct([...near, ..._pairs(typed, singles).where(fits)]);
  bool sameIssuerType(IsinFix fix) => fix.isin[2] == typed[2];
  return [
    ...all.where(sameIssuerType),
    ...all.where((fix) => !sameIssuerType(fix)),
  ].take(_mostFixes).toList();
}

List<IsinFix> _guesses(
  Iterable<IsinFix> all,
  String typed,
  BondCompanies companies,
) {
  final found = _distinct(
    all.where(
      (fix) =>
          isValidIsin(fix.isin) &&
          (fix.isin[2] == 'E' || typed[2] != 'E') &&
          companies.hasShapeOfBond(fix.isin, bondsOnly: true),
    ),
  );
  return found.length > _mostGuesses ? const [] : found;
}

List<IsinFix> _distinct(Iterable<IsinFix> all) {
  final seen = <String>{};
  return all.where((fix) => seen.add(fix.isin)).toList();
}

Iterable<IsinFix> _lookAlikes(String typed) sync* {
  for (final group in _groups) {
    for (var at = _firstOpen; at < typed.length; at++) {
      if (!group.contains(typed[at])) continue;
      for (final meant in group.split('')) {
        if (meant == typed[at]) continue;
        yield (
          isin: typed.replaceRange(at, at + 1, meant),
          kind: FixKind.lookAlike,
          changes: [(place: at + 1, typed: typed[at], meant: meant)],
        );
      }
    }
  }
}

Iterable<IsinFix> _pairs(String typed, List<IsinFix> singles) sync* {
  for (final first in singles) {
    for (final second in singles) {
      final (a, b) = (first.changes.single, second.changes.single);
      if (a.place >= b.place) continue;
      yield (
        isin: first.isin.replaceRange(b.place - 1, b.place, b.meant),
        kind: FixKind.lookAlike,
        changes: [a, b],
      );
    }
  }
}

Iterable<IsinFix> _swaps(String typed) sync* {
  for (var at = _firstOpen; at < typed.length - 1; at++) {
    final (left, right) = (typed[at], typed[at + 1]);
    yield (
      isin: typed.replaceRange(at, at + 2, '$right$left'),
      kind: FixKind.swapped,
      changes: [
        (place: at + 1, typed: left, meant: right),
        (place: at + 2, typed: right, meant: left),
      ],
    );
  }
}

Iterable<IsinFix> _withoutOne(String typed) sync* {
  for (var at = _firstOpen; at < typed.length; at++) {
    yield (
      isin: typed.replaceRange(at, at + 1, ''),
      kind: FixKind.extra,
      changes: [(place: at + 1, typed: typed[at], meant: '')],
    );
  }
}

Iterable<IsinFix> _withOneMore(String typed) sync* {
  for (var at = _firstOpen; at <= typed.length; at++) {
    for (final meant in _signs.split('')) {
      yield (
        isin: typed.replaceRange(at, at, meant),
        kind: FixKind.missing,
        changes: [(place: at + 1, typed: '', meant: meant)],
      );
    }
  }
}
