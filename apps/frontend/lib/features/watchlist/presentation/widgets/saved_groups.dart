import 'package:flutter/material.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/page_look.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/changed_values.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/domain/usecases/value_per_unit.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/default_history.dart';
import 'package:app/features/watchlist/presentation/widgets/details_parts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_editor.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_sources.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/group_card.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_box.dart';
import 'package:app/features/watchlist/presentation/widgets/payout_box.dart';
import 'package:app/features/watchlist/presentation/widgets/plan_message.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_block.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/features/watchlist/presentation/widgets/security_box.dart';
import 'package:app/features/watchlist/presentation/widgets/value_per_unit_row.dart';
import 'package:app/l10n/app_localizations.dart';

const _gap = SizedBox(height: AppSpace.s);

/// The groups A, B, C and D of the Add form with a saved bond, only for
/// reading (FE-D-49).
class SavedGroups extends ReadingWidget {
  const SavedGroups(this.bond, {super.key});

  final SavedBond bond;

  @override
  Widget build(BuildContext context, StateReader ref) {
    final groups = _Groups(
      AppLocalizations.of(context),
      bond,
      today: ref.watch(indiaDayProvider),
      hidden: ref.watch(frameProvider.select((frame) => frame.amountsHidden)),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppCard.gap,
      children: [
        groups.identity(),
        groups.economics(),
        groups.terms(),
        groups.target(),
      ],
    );
  }
}

class _Groups {
  _Groups(this.words, this.bond, {required this.today, required this.hidden});

  final AppLocalizations words;
  final SavedBond bond;
  final DateTime today;
  final bool hidden;

  BondFacts get site => bond.site;
  OwnValues get own => bond.own;
  late final facts = own.over(site);

  Widget _box(
    Fact fact, {
    RiskSign? risk,
    bool careful = false,
    bool alarm = false,
  }) => FactBox(
    label: words.factName(factLabels[fact]!)!,
    value: factText(words, fact, facts),
    fetched: true,
    mark:
        risk?.mark ??
        (careful || isChanged(fact, site, own) ? BoxMark.notice : null),
    alarm: alarm,
    own: own.has(fact),
    look: switch (fact) {
      Fact.company => companyStyle,
      Fact.payoutCycle => cycleStyle,
      _ => null,
    },
  );

  Widget? _note(Fact fact) => TypedNote.of(words, fact, bond);

  /// Blue, only where no orange line tells the change already.
  Widget? _change(Fact fact) =>
      _note(fact) == null ? ChangedNote.of(words, fact, bond) : null;

  Widget _pair(Fact first, Fact second) => FactPair(
    _box(first),
    _box(second),
    firstNote: _note(first),
    secondNote: _note(second),
    firstChange: _change(first),
    secondChange: _change(second),
  );

  Widget _plain(String label, String? value, {bool hidden = false}) =>
      FactBox(label: label, value: value, fetched: true, hidden: hidden);

  Widget identity() => GroupCard(
    words.groupIdentity,
    children: [
      _box(Fact.company),
      ?_note(Fact.company) ?? _change(Fact.company),
      _gap,
      RatingBlock(
        facts,
        site: site,
        words: words,
        own: own.has(Fact.rating),
        changed: isChanged(Fact.rating, site, own),
        siteLine: _note(Fact.rating),
        change: _change(Fact.rating),
        better: ownRatingIsBetter(site, own),
        open: true,
      ),
    ],
  );

  Widget economics() {
    final expected = bond.input.expectedYield;
    final couponText = words.couponText(facts);
    final end = facts.maturityDate;
    return GroupCard(
      words.groupEconomics,
      children: [
        FactPair(
          _box(Fact.coupon, careful: couponText != null),
          _plain(
            words.expectedYield,
            expected == null ? null : percent(expected),
          ),
          firstNote: couponText == null
              ? _note(Fact.coupon)
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [?_note(Fact.coupon), CarefulNote(couponText)],
                ),
          firstChange: _change(Fact.coupon),
        ),
        _gap,
        FactPair(
          _box(Fact.faceValue),
          _box(Fact.payoutCycle, risk: payoutRisk(facts)),
          firstNote: _note(Fact.faceValue),
          secondNote: _note(Fact.payoutCycle),
          firstChange: _change(Fact.faceValue),
          secondChange: _change(Fact.payoutCycle),
        ),
        // Without a coupon the line under Coupon says it already.
        if (!isZeroCoupon(facts))
          RiskNote(
            payoutRisk(facts) ?? payoutRisk(site),
            end == null
                ? words.atMaturityNoteNoDate
                : words.atMaturityNote(dayWords(end)),
          ),
        PayoutBox(
          bond.plan,
          payoutCycle: facts.payoutCycle,
          noCoupon: isZeroCoupon(facts),
        ),
      ],
    );
  }

  Widget terms() {
    final ended = hasEnded(facts, today);
    return GroupCard(
      words.groupTerms,
      children: [
        _pair(Fact.issuerType, Fact.listingStatus),
        _gap,
        FactPair(
          _box(
            Fact.maturityDate,
            risk: facts.noEndDate ? RiskSign.noEndDate : null,
            alarm: ended,
          ),
          _box(Fact.creditDay),
          firstNote: _note(Fact.maturityDate),
          secondNote: _note(Fact.creditDay),
          firstChange: _change(Fact.maturityDate),
          secondChange: _change(Fact.creditDay),
        ),
        _gap,
        const DefaultHistory(),
        _gap,
        SecurityBox(
          facts,
          own: own.has(Fact.secured),
          changed: isChanged(Fact.secured, site, own),
          note: switch ([
            ?_note(Fact.secured) ?? _change(Fact.secured),
            ?ChangedNote.ofCover(words, bond),
          ]) {
            [] => null,
            final notes => Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: notes,
            ),
          },
          unprotected: CountedRisk(site, own, today).has(RiskSign.unsecured),
          open: true,
        ),
        // The cover belongs to the website's word, not to an own one.
        if (!own.has(Fact.secured) && coverStep(facts) == CoverStep.low)
          RiskNote(RiskSign.lowCover, words.riskLowCover),
        if (!ended) ...[_gap, LiquidityBox(facts, saved: true)],
        if (FactSourcesLine.isKnown(site)) ...[
          _gap,
          FactSourcesLine(site, own),
        ],
      ],
    );
  }

  Widget target() {
    final OwnerInput(:targetMinor, :quantity, :broker, :note) = bond.input;
    return GroupCard(
      words.groupTarget,
      children: [
        FactPair(
          _plain(
            words.targetInvested,
            targetMinor == null ? null : typedRupees(targetMinor),
            hidden: hidden,
          ),
          _plain(
            words.plannedQuantity,
            quantity == null ? null : typedRupees(quantity * 100),
          ),
        ),
        _gap,
        ValuePerUnitRow(
          targetMinor == null || quantity == null
              ? null
              : valuePerUnit(typedRupees(targetMinor), '$quantity'),
          hidden: hidden,
        ),
        if (!hasEnded(facts, today))
          SavedPlanMessage(facts, quantity: quantity),
        _gap,
        _plain(words.broker, broker),
        _gap,
        _plain(words.sourceNote, note),
      ],
    );
  }
}
