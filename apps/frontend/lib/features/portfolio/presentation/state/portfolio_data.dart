import 'package:app/core/utils/state.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';

final holdingsProvider = LoadedProvider<List<HeldBond>>(
  (ref) => ref.watch(portfolioRepositoryProvider).holdings(),
  retry: (_, _) => null,
);

final cashflowProvider = loadedFor<CashflowYear, int>(
  (ref, year) => ref.watch(portfolioRepositoryProvider).cashflow(year),
);

/// A bond, and the goals it can be linked to while it has none.
typedef BondAndGoals = ({BondPage page, List<OpenGoal> goals});

final bondPageProvider = loadedFor<BondAndGoals, String>((ref, id) async {
  final store = ref.watch(portfolioRepositoryProvider);
  final page = await store.bond(id);
  return (
    page: page,
    goals: page.goal == null ? await store.openGoals() : const <OpenGoal>[],
  );
});

typedef MonthOfBond = ({String bondId, DateTime month});

final paymentProvider = loadedFor<PaymentMonth, MonthOfBond>(
  (ref, one) =>
      ref.watch(portfolioRepositoryProvider).payment(one.bondId, one.month),
);

/// Reads everything of the Portfolio again after something was stored.
void reloadPortfolio(StateReader ref) => ref
  ..invalidate(holdingsProvider)
  ..invalidate(cashflowProvider)
  ..invalidate(bondPageProvider)
  ..invalidate(paymentProvider);
