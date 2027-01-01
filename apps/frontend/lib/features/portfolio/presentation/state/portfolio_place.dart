import 'dart:ui' show VoidCallback;

import 'package:app/core/router/app_router.dart';
import 'package:app/core/utils/state.dart';

enum PortfolioTab { holdings, payouts }

/// What of the Portfolio is open: a tab, or the page of one bond on top of it.
/// [toGoal] leads back to the goal the bond was opened from.
typedef PortfolioPlace = ({
  PortfolioTab tab,
  String? bondId,
  VoidCallback? toGoal,
});

extension PortfolioPlaceRules on PortfolioPlace {
  /// The round button stands on Holdings only.
  bool get hasAdd => tab == PortfolioTab.holdings && bondId == null;
}

class PortfolioPlaceController extends Store<PortfolioPlace> {
  static const PortfolioPlace _start = (
    tab: PortfolioTab.holdings,
    bondId: null,
    toGoal: null,
  );

  @override
  PortfolioPlace build() => _start;

  void toStart() => state = _start;

  void show(PortfolioTab tab) => state = (tab: tab, bondId: null, toGoal: null);

  void openBond(String id, {VoidCallback? toGoal}) =>
      state = (tab: state.tab, bondId: id, toGoal: toGoal);

  void closeBond() => show(state.tab);
}

final portfolioPlaceProvider =
    StoreProvider<PortfolioPlaceController, PortfolioPlace>(
      PortfolioPlaceController.new,
    );

/// The Portfolio, as the menu and "+" see it.
class PortfolioDoor implements TabPlace {
  const PortfolioDoor();

  @override
  void toStart(StateReader ref) =>
      ref.read(portfolioPlaceProvider.notifier).toStart();

  @override
  bool hasAdd(StateReader ref) => ref.watch(portfolioPlaceProvider).hasAdd;
}
