import 'package:app/core/utils/state.dart';

enum PortfolioTab { holdings, payouts }

/// What of the Portfolio is open: a tab, or the page of one bond on top of it.
typedef PortfolioPlace = ({PortfolioTab tab, String? bondId, String? fromGoal});

extension PortfolioPlaceRules on PortfolioPlace {
  /// The round button stands on Holdings only.
  bool get hasAdd => tab == PortfolioTab.holdings && bondId == null;
}

class PortfolioPlaceController extends Store<PortfolioPlace> {
  static const PortfolioPlace _start = (
    tab: PortfolioTab.holdings,
    bondId: null,
    fromGoal: null,
  );

  @override
  PortfolioPlace build() => _start;

  void toStart() => state = _start;

  void show(PortfolioTab tab) =>
      state = (tab: tab, bondId: null, fromGoal: null);

  /// [fromGoal] is the goal that Back leads to.
  void openBond(String id, {String? fromGoal}) =>
      state = (tab: state.tab, bondId: id, fromGoal: fromGoal);

  void closeBond() => show(state.tab);
}

final portfolioPlaceProvider =
    StoreProvider<PortfolioPlaceController, PortfolioPlace>(
      PortfolioPlaceController.new,
    );
