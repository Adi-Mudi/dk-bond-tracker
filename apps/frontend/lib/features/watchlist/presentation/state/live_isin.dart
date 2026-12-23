import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/domain/usecases/look_alikes.dart';

class LiveIsin {
  factory LiveIsin(String typed) {
    final isin = cleanIsin(typed);
    final slip = firstSlip(typed);
    final whole = slip == null && isin.length == isinLength;
    final fits = whole && isValidIsin(isin);
    return LiveIsin._(
      count: isin.runes.length,
      slip: slip,
      fits: fits,
      mistyped: whole && !fits,
      hints: whole && !fits ? lookAlikes(isin) : const [],
    );
  }

  const LiveIsin._({
    required this.count,
    required this.slip,
    required this.fits,
    required this.mistyped,
    required this.hints,
  });

  final int count;
  final IsinSlip? slip;
  final bool fits;
  final bool mistyped;
  final List<LookAlike> hints;
}
