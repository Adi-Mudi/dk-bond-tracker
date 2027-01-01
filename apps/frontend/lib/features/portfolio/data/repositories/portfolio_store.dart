import 'package:app/core/utils/state.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';

/// The store on the engine takes this place when contract 0.9.0 is built.
/// Until then no page of the app leads here, and the tests bring their own.
final portfolioRepositoryProvider = SharedProvider<PortfolioRepository>(
  (ref) => throw UnsupportedError('The Portfolio has no engine yet'),
);
