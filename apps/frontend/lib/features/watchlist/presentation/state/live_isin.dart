import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/domain/usecases/isin_fixes.dart';

class LiveIsin {
  factory LiveIsin(String typed, BondCompanies companies) {
    final isin = cleanIsin(typed);
    final slip = slipToShow(typed);
    final fits = isValidIsin(isin);
    final firstWrong = firstSlip(typed)?.place ?? isin.length + 1;
    final readable = firstWrong > 7 && isin.length > 6 && !companies.isEmpty;
    final ofCompany = readable && isin.startsWith('INE');
    final company = ofCompany ? companies.nameOf(isin) : null;
    final typeKnown =
        !ofCompany ||
        firstWrong < 10 ||
        isin.length < 9 ||
        companies.types.contains(isin.substring(7, 9));
    return LiveIsin._(
      count: isin.runes.length,
      slip: slip,
      fits: fits,
      mistyped: slip == null && isin.length == isinLength && !fits,
      hints: fits ? const [] : isinFixes(isin, companies),
      company: company,
      unknownCompany: ofCompany && company == null
          ? isin.substring(3, 7)
          : null,
      unknownType: typeKnown ? null : isin.substring(7, 9),
    );
  }

  const LiveIsin._({
    required this.count,
    required this.slip,
    required this.fits,
    required this.mistyped,
    required this.hints,
    required this.company,
    required this.unknownCompany,
    required this.unknownType,
  });

  final int count;
  final IsinSlip? slip;
  final bool fits;
  final bool mistyped;
  final List<IsinFix> hints;
  final String? company;
  final String? unknownCompany;
  final String? unknownType;

  bool get wrong => count >= isinLength && !fits;
}
