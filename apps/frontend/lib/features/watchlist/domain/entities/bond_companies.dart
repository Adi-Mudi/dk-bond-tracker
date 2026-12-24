final _government = RegExp(r'^IN[0-4][0-9]{9}$');

class BondCompanies {
  const BondCompanies({
    this.names = const {},
    this.types = const {},
    this.bondTypes = const {},
  });

  factory BondCompanies.parse(String text) {
    final rows = [
      for (final line in text.split('\n'))
        if (line.isNotEmpty) line.split('\t'),
    ];
    Set<String> words(String key) =>
        rows.firstWhere((row) => row.first == key)[1].split(' ').toSet();
    return BondCompanies(
      names: {
        for (final [code, name] in rows)
          if (code.length == 4) code: name,
      },
      types: words('types'),
      bondTypes: words('bondTypes'),
    );
  }

  static const none = BondCompanies();

  final Map<String, String> names;
  final Set<String> types;
  final Set<String> bondTypes;

  bool get isEmpty => names.isEmpty;

  String? nameOf(String isin) =>
      isin.startsWith('INE') && isin.length > 6 ? names[_code(isin)] : null;

  bool knows(String isin) =>
      !isEmpty && isin.startsWith('INE') && hasShapeOfBond(isin);

  bool hasShapeOfBond(String isin, {bool bondsOnly = false}) =>
      isEmpty ||
      (isin.startsWith('INE')
          ? names.containsKey(_code(isin)) &&
                (bondsOnly ? bondTypes : types).contains(isin.substring(7, 9))
          : _government.hasMatch(isin));

  String _code(String isin) => isin.substring(3, 7);
}
