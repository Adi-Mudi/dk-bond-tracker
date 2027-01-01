import 'package:app/features/portfolio/domain/entities/held_bond.dart';

/// The row of chips above the list.
enum HoldingGroup { all, danger, onGoing, maturing }

bool inGroup(HeldBond bond, HoldingGroup group) => switch (group) {
  HoldingGroup.all => true,
  HoldingGroup.danger => bond.state == BondState.danger,
  HoldingGroup.onGoing => bond.state == BondState.onGoing,
  HoldingGroup.maturing =>
    bond.state == BondState.maturing || bond.state == BondState.matured,
};

/// What the filter window asks for.
enum FilterPart { state, payment, payout, broker, rating, goal }

/// A value of the filter: a [BondState], true or false for a payment to enter,
/// a [PayoutCycle], or the name of a broker, a rating or a goal. Null is a
/// bond that has none.
typedef FilterValue = Object?;

/// Names a broker has in the app; any other reference is a demat number.
const _brokers = {
  'GoldenPi',
  'Grip',
  'Grip Invest',
  'IndiaBonds',
  'Zerodha-Kite',
};

FilterValue valueOf(HeldBond bond, FilterPart part) => switch (part) {
  FilterPart.state => bond.state,
  FilterPart.payment => bond.payoutsDue > 0,
  FilterPart.payout => bond.cycle,
  FilterPart.broker =>
    _brokers.contains(bond.brokerRef) ? bond.brokerRef : bond.broker,
  FilterPart.rating => bond.rating,
  FilterPart.goal => bond.goalName,
};

/// The chosen values; a part without one lets every bond through.
typedef HoldingFilter = Map<FilterPart, Set<FilterValue>>;

bool passes(HeldBond bond, HoldingFilter filter) => filter.entries.every(
  (one) => one.value.isEmpty || one.value.contains(valueOf(bond, one.key)),
);

/// Company, ISIN, broker or goal; capital letters do not matter.
bool found(HeldBond bond, String query) {
  final wanted = query.trim().toLowerCase();
  return [
    bond.company,
    bond.isin,
    bond.broker,
    bond.brokerRef,
    bond.goalName,
  ].nonNulls.any((text) => text.toLowerCase().contains(wanted));
}

/// The values of [part], each with its bonds: in the order of the list, the
/// cycles from the shortest to the longest.
Map<FilterValue, int> countsOf(List<HeldBond> bonds, FilterPart part) {
  final counts = <FilterValue, int>{};
  for (final bond in bonds) {
    counts.update(valueOf(bond, part), (n) => n + 1, ifAbsent: () => 1);
  }
  if (part != FilterPart.payout) return counts;
  return {
    for (final cycle in [...PayoutCycle.values, null]) cycle: ?counts[cycle],
  };
}
