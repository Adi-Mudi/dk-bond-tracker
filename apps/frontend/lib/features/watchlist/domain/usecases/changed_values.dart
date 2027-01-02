import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/features/watchlist/domain/usecases/own_input.dart';

/// True when the owner typed something else than the websites say (FE-D-43).
/// A fact that no website told is not changed.
bool isChanged(Fact fact, BondFacts site, OwnValues own) {
  if (!own.has(fact)) return false;
  // The box is closed and says "At maturity".
  if (fact == Fact.creditDay && own.over(site).payoutCycle == 'atMaturity') {
    return false;
  }
  final told = siteValue(fact, site);
  final typed = own.value(fact);
  // The same company name in other capital letters is the same name.
  if (fact == Fact.company && told is String && typed is String) {
    return told.toLowerCase() != typed.toLowerCase();
  }
  return told != null && told != typed;
}

/// The changed boxes in the order of the form. Rating and Rating Agency are
/// one pair: both count.
Set<NeededBox> changedBoxes(BondFacts site, OwnValues own) => {
  for (final box in NeededBox.values)
    if (box.fact case final fact? when isChanged(fact, site, own)) box,
};
