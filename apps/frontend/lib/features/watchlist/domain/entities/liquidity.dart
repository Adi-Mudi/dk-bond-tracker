/// How often a bond was traded on NSE on the last 30 trading days (LIQ-01).
enum LiquidityGrade { liquid, active, thin, noTrades }

class TradedDay {
  const TradedDay({
    required this.on,
    required this.bonds,
    required this.valueMinor,
    this.priceMinor,
  });

  final DateTime on;
  final int bonds;
  final int valueMinor;
  final int? priceMinor;
}

class Liquidity {
  const Liquidity({
    this.grade,
    this.daysKnown = 0,
    this.daysTraded = 0,
    this.lastTraded,
    this.lastPriceMinor,
    this.bonds = 0,
    this.valueMinor = 0,
    this.trades = 0,
    this.bondsPerDay,
    this.latest = const [],
    this.asOf,
    this.reading = false,
  });

  static const allDays = 30;

  /// Null while not all days are known.
  final LiquidityGrade? grade;
  final int daysKnown;
  final int daysTraded;
  final DateTime? lastTraded;
  final int? lastPriceMinor;
  final int bonds;
  final int valueMinor;
  final int trades;

  /// Bonds on an average day with trades.
  final int? bondsPerDay;

  /// The latest days with trades, the newest first.
  final List<TradedDay> latest;
  final DateTime? asOf;

  /// The days are being read from NSE now.
  final bool reading;
}
