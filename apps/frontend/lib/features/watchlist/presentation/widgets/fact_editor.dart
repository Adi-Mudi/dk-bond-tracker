import 'package:flutter/material.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/usecases/own_input.dart';
import 'package:app/features/watchlist/domain/usecases/rating_list.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/own_fact.dart';
import 'package:app/l10n/app_localizations.dart';

const _agencies = [
  Agency('crisil'),
  Agency('icra'),
  Agency('care'),
  Agency('acuite'),
  Agency('indiaRatings'),
  Agency('other'),
];
const _cycles = ['monthly', 'quarterly', 'halfYearly', 'annual', 'atMaturity'];
const _issuers = ['corporate_bond', 'ncd', 'sdi', 'government', 'fd', 'nbfc'];
const _listings = ['listed', 'unlisted'];
const _typedFacts = {Fact.company, Fact.coupon, Fact.faceValue, Fact.creditDay};

/// The key of each fact in the texts.
const factLabels = {
  Fact.company: 'company',
  Fact.rating: 'rating',
  Fact.coupon: 'couponPercent',
  Fact.faceValue: 'faceValue',
  Fact.payoutCycle: 'payoutCycle',
  Fact.issuerType: 'issuerType',
  Fact.listingStatus: 'listingStatus',
  Fact.maturityDate: 'maturityDate',
  Fact.creditDay: 'creditDay',
  Fact.secured: 'secured',
};

/// Opens the box or the list with which the owner enters an own value.
class FactEditor {
  const FactEditor({
    required this.words,
    required this.site,
    required this.counted,
    required this.edits,
    required this.store,
    required this.typed,
  });

  final AppLocalizations words;
  final BondFacts site;
  final BondFacts counted;
  final OwnEdits edits;
  final OwnValuesController store;
  final TypedFields typed;

  void put(Fact fact, Object? value) => store.put(
    fact,
    withOwn(edits.own, site, fact, value).has(fact) ? value : null,
  );

  Future<void> edit(BuildContext context, Fact fact) async {
    if (edits.wrong) return typed.openBox.requestFocus();
    if (_typedFacts.contains(fact)) return store.open(fact);
    store.leave();
    switch (fact) {
      case Fact.payoutCycle:
        final cycle = await _choose(context, fact, _cycles);
        if (cycle != null) put(fact, cycle);
      case Fact.issuerType:
        final type = await _choose(context, fact, _issuers);
        if (type != null) put(fact, type);
      case Fact.listingStatus:
        final status = await _choose(context, fact, _listings);
        if (status != null) put(fact, status);
      case Fact.secured:
        final secured = await showChoice(
          context,
          title: words.factSecured,
          answers: [(true, words.secured), (false, words.unsecured)],
          current: counted.secured,
        );
        if (secured != null) put(fact, secured);
      case Fact.maturityDate:
        final end = await showEndDate(context, current: counted.maturityDate);
        if (end != null) put(fact, end);
      case _:
        await rating(context);
    }
  }

  Future<String?> _choose(BuildContext context, Fact fact, List<String> all) {
    final (name, current) = switch (fact) {
      Fact.payoutCycle => (words.payoutCycleName, counted.payoutCycle),
      Fact.issuerType => (words.issuerTypeName, counted.issuerType),
      _ => (words.listingStatusName, counted.listingStatus),
    };
    return showChoice(
      context,
      title: words.factName(factLabels[fact]!)!,
      answers: [for (final one in all) (one, name(one)!)],
      current: current,
    );
  }

  /// A new grade keeps the agency; without one the list of agencies follows.
  Future<void> rating(BuildContext context) async {
    if (edits.wrong) return typed.openBox.requestFocus();
    store.leave();
    final offered = site.rating;
    final grade = await showChoice(
      context,
      title: words.factRating,
      answers: [
        if (offered != null && !gradeNames.contains(offered))
          (offered, offered),
        for (final one in gradeNames) (one, one),
        ('', words.unrated),
      ],
      current: counted.rating ?? ((counted.unrated ?? false) ? '' : null),
    );
    if (grade == null) return;
    if (grade.isEmpty) return put(Fact.rating, (grade: null, agency: null));
    final known = counted.agency ?? site.agency;
    if (known != null || !context.mounted) {
      return put(Fact.rating, (grade: grade, agency: known ?? _agencies.last));
    }
    final chosen = await _chooseAgency(context);
    put(Fact.rating, (grade: grade, agency: chosen ?? _agencies.last));
  }

  Future<void> agency(BuildContext context) async {
    final grade = counted.rating;
    if (grade == null) return rating(context);
    if (edits.wrong) return typed.openBox.requestFocus();
    store.leave();
    final chosen = await _chooseAgency(context);
    if (chosen != null) put(Fact.rating, (grade: grade, agency: chosen));
  }

  Future<Agency?> _chooseAgency(BuildContext context) {
    final shown = site.agency;
    return showChoice(
      context,
      title: words.factAgency,
      answers: [
        if (shown != null && !_agencies.contains(shown))
          (shown, words.agencyName(shown)),
        for (final one in _agencies) (one, words.agencyName(one)),
      ],
      current: counted.agency,
    );
  }
}
