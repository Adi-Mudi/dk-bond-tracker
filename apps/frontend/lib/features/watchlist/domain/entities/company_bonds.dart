typedef CompanyBond = ({String isin, double? rate, DateTime? maturity});

class CompanyBonds {
  const CompanyBonds([this._rows = const {}]);

  factory CompanyBonds.parse(String text) => CompanyBonds({
    for (final line in text.split('\n'))
      if (line.isNotEmpty) line.substring(0, 4): line.substring(5),
  });

  static const none = CompanyBonds();

  final Map<String, String> _rows;

  List<CompanyBond> startingWith(String typed, DateTime now) {
    final code = typed.substring(3, 7);
    final today = DateTime(now.year, now.month, now.day);
    return [
      for (final row in _rows[code]?.split(';') ?? const <String>[])
        if ('INE$code$row'.startsWith(typed))
          if (_bond(code, row.split(',')) case final bond
              when !(bond.maturity?.isBefore(today) ?? false))
            bond,
    ]..sort(_soonestFirst);
  }

  CompanyBond _bond(String code, List<String> parts) => (
    isin: 'INE$code${parts[0]}',
    rate: double.tryParse(parts[1]),
    maturity: DateTime.tryParse(parts[2]),
  );
}

int _soonestFirst(CompanyBond a, CompanyBond b) {
  final byDay = switch ((a.maturity, b.maturity)) {
    (final left?, final right?) => left.compareTo(right),
    (null, null) => 0,
    (null, _) => 1,
    (_, null) => -1,
  };
  return byDay == 0 ? a.isin.compareTo(b.isin) : byDay;
}
