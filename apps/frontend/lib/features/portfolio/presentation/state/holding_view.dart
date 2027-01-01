import 'package:app/core/utils/state.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/holding_filter.dart';

/// Chip, search and filter; the search and the filter hold for both tabs.
typedef HoldingView = ({
  HoldingGroup group,
  bool isSearching,
  String query,
  HoldingFilter filter,
});

extension HoldingViewRules on HoldingView {
  int get chosen => filter.values.fold(0, (sum, values) => sum + values.length);

  /// Passes the search and the filter.
  bool lets(HeldBond bond) => found(bond, query) && passes(bond, filter);
}

class HoldingViewController extends Store<HoldingView> {
  static const HoldingView _all = (
    group: HoldingGroup.all,
    isSearching: false,
    query: '',
    filter: {},
  );

  @override
  HoldingView build() => _all;

  void showAll() => state = _all;

  void _set({
    HoldingGroup? group,
    bool? isSearching,
    String? query,
    HoldingFilter? filter,
  }) => state = (
    group: group ?? state.group,
    isSearching: isSearching ?? state.isSearching,
    query: query ?? state.query,
    filter: filter ?? state.filter,
  );

  void choose(HoldingGroup group) => _set(group: group);

  /// Closing the search also forgets it.
  void toggleSearch() => _set(isSearching: !state.isSearching, query: '');

  void search(String query) => _set(query: query);

  void toggle(FilterPart part, FilterValue value) {
    final chosen = state.filter[part] ?? const {};
    _set(
      filter: {
        ...state.filter,
        part: chosen.contains(value)
            ? chosen.difference({value})
            : {...chosen, value},
      },
    );
  }

  void clearFilter() => _set(filter: const {});
}

final holdingViewProvider = StoreProvider<HoldingViewController, HoldingView>(
  HoldingViewController.new,
);
