import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/changed_values.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/coupon_and_yield.dart';
import 'package:app/features/watchlist/presentation/widgets/default_history.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_editor.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/group_card.dart';
import 'package:app/features/watchlist/presentation/widgets/own_fact.dart';
import 'package:app/features/watchlist/presentation/widgets/owner_field.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_block.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/features/watchlist/presentation/widgets/security_box.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_box.dart';
import 'package:app/features/watchlist/presentation/widgets/payout_box.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/l10n/app_localizations.dart';

/// The value of a fact in the words of the form; null when it is not known.
String? factText(AppLocalizations words, Fact fact, BondFacts facts) =>
    switch (fact) {
      Fact.company => facts.company,
      Fact.rating =>
        facts.rating ?? ((facts.unrated ?? false) ? words.unrated : null),
      Fact.coupon => switch (facts.couponPercent) {
        final rate? => rate == 0 ? words.noCoupon : percent(rate),
        null => null,
      },
      Fact.faceValue => switch (facts.faceValueMinor) {
        final paise? => rupees(paise),
        null => null,
      },
      Fact.payoutCycle => words.payoutCycleName(facts.payoutCycle),
      Fact.issuerType => words.issuerTypeName(facts.issuerType),
      Fact.listingStatus => words.listingStatusName(facts.listingStatus),
      Fact.maturityDate => switch (facts.maturityDate) {
        final day? => dayWords(day),
        null => facts.noEndDate ? words.noEndDate : null,
      },
      Fact.creditDay =>
        facts.payoutCycle == 'atMaturity'
            ? words.cycleAtMaturity
            : facts.creditDay?.toString(),
      Fact.secured => switch (facts.secured) {
        true => words.secured,
        false => words.unsecured,
        null => null,
      },
    };

/// What the websites say, with the agency beside a rating.
String? siteText(AppLocalizations words, Fact fact, BondFacts site) {
  final text = factText(words, fact, site);
  final agency = fact == Fact.rating && site.rating != null
      ? site.agency
      : null;
  return agency == null ? text : '$text ${words.agencyName(agency)}';
}

/// The boxes with the facts of the websites; each can hold an own value.
class BondFactsView extends ReadingWidget {
  const BondFactsView({
    required this.facts,
    required this.isin,
    required this.typed,
    required this.editable,
    required this.today,
    this.needed = const {},
    super.key,
  });

  /// What the websites told; null before anything was found.
  final BondFacts? facts;
  final String isin;
  final TypedFields typed;

  /// Shows the pencils and the own values.
  final bool editable;
  final DateTime today;

  /// The boxes Save found empty.
  final Set<NeededBox> needed;

  @override
  Widget build(BuildContext context, StateReader ref) => _Boxes(
    words: AppLocalizations.of(context),
    known: facts != null,
    site: facts ?? BondFacts(isin: isin),
    edits: editable ? ref.watch(ownValuesProvider) : const OwnEdits(),
    store: ref.read(ownValuesProvider.notifier),
    typed: typed,
    editable: editable,
    today: today,
    needed: needed,
  );
}

class _Boxes extends StatelessWidget {
  _Boxes({
    required this.words,
    required this.known,
    required this.site,
    required this.edits,
    required this.store,
    required this.typed,
    required this.editable,
    required this.today,
    required this.needed,
  }) : counted = edits.own.over(site),
       risk = CountedRisk(site, edits.own, today);

  late final _editor = FactEditor(
    words: words,
    site: site,
    counted: counted,
    edits: edits,
    store: store,
    typed: typed,
  );

  final AppLocalizations words;
  final bool known;
  final BondFacts site;
  final BondFacts counted;
  final CountedRisk risk;
  final OwnEdits edits;
  final OwnValuesController store;
  final TypedFields typed;
  final bool editable;
  final DateTime today;
  final Set<NeededBox> needed;

  OwnValues get own => edits.own;

  bool get _atMaturity => counted.payoutCycle == 'atMaturity';

  String _startText(Fact fact) => switch (fact) {
    Fact.coupon => switch (counted.couponPercent) {
      final rate? => rate == 0 ? '0' : percent(rate),
      null => '',
    },
    Fact.faceValue => switch (counted.faceValueMinor) {
      final paise? => typedRupees(paise),
      null => '',
    },
    Fact.company => counted.company ?? '',
    _ => '${counted.creditDay ?? ''}',
  };

  Widget _box(
    BuildContext context,
    Fact fact, {
    RiskSign? risk,
    bool careful = false,
    bool alarm = false,
    bool fill = false,
  }) {
    final label = words.factName(factLabels[fact]!)!;
    final closed = fact == Fact.creditDay && _atMaturity;
    if (edits.open == fact && !closed) {
      return OpenBox(
        key: ValueKey(fact),
        fact: fact,
        label: label,
        start: _startText(fact),
        focus: typed.openBox,
        wrong: edits.wrong,
        onKeep: (value) => _editor.put(fact, value),
        onLeave: store.leave,
        onWrong: (wrong) => store.wrong(wrong: wrong),
      );
    }
    return FactBox(
      label: label,
      value: factText(words, fact, counted),
      fetched: known || editable || closed,
      hint: editable ? _hint(fact) : null,
      needed: needed.any((box) => box.fact == fact) && !closed,
      mark:
          risk?.mark ??
          (careful || isChanged(fact, site, own) ? BoxMark.notice : null),
      alarm: alarm,
      fill: fill,
      own: own.has(fact) && !closed,
      look: fact == Fact.company ? companyStyle : null,
      onEdit: editable ? () => _editor.edit(context, fact).ignore() : null,
    );
  }

  String _hint(Fact fact) => switch (fact) {
    Fact.company => words.companyHint,
    Fact.coupon => words.couponHint,
    Fact.faceValue => words.faceValueHint,
    Fact.creditDay => words.creditDayHint,
    _ => words.choose,
  };

  String? _wrong(Fact fact) => switch (fact) {
    Fact.company => words.companyTooLong,
    Fact.coupon => words.couponWrong,
    Fact.faceValue => words.faceValueWrong,
    _ => words.creditDayWrong,
  };

  /// What stands under a box: the slip, or what the websites say.
  Widget? _note(Fact fact) {
    final closed = fact == Fact.creditDay && _atMaturity;
    if (edits.open == fact) {
      return closed
          ? OwnerError(words.atMaturityClosed)
          : edits.wrong
          ? OwnerError(_wrong(fact))
          : null;
    }
    if (!own.has(fact) || closed) return null;
    final told = siteText(words, fact, site);
    if (told != null && !isChanged(fact, site, own)) return null;
    return WebsiteLine(
      told,
      label: words.factName(factLabels[fact]!)!,
      onUse: () => store.put(fact, null),
    );
  }

  @override
  Widget build(BuildContext context) {
    final maturity = counted.maturityDate;
    final payout = payoutRisk(counted) ?? payoutRisk(site);
    final couponText = words.couponText(counted);
    const gap = SizedBox(height: AppSpace.s);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppCard.gap,
      children: [
        GroupCard(
          words.groupIdentity,
          needed: true,
          children: [
            _box(context, Fact.company),
            ?_note(Fact.company),
            gap,
            _Ratings(
              this,
              onEditRating: editable
                  ? () => _editor.rating(context).ignore()
                  : null,
              onEditAgency: editable
                  ? () => _editor.agency(context).ignore()
                  : null,
            ),
          ],
        ),
        GroupCard(
          words.groupEconomics,
          needed: true,
          children: [
            CouponAndYield(
              coupon: _box(
                context,
                Fact.coupon,
                careful: couponText != null,
                // "Needed" under Expected Yield alone must not stretch Coupon.
                fill:
                    needed.contains(NeededBox.coupon) ||
                    !needed.contains(NeededBox.expectedYield),
              ),
              couponNote: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  ?_note(Fact.coupon),
                  if (couponText != null) CarefulNote(couponText),
                ],
              ),
              expectedYield: typed.expectedYield,
              needed: needed.contains(NeededBox.expectedYield),
            ),
            gap,
            FactPair(
              _box(context, Fact.faceValue),
              _box(context, Fact.payoutCycle, risk: payoutRisk(counted)),
              firstNote: _note(Fact.faceValue),
              secondNote: _note(Fact.payoutCycle),
            ),
            // Without a coupon the line under Coupon says it already.
            if (!isZeroCoupon(counted))
              RiskNote(
                payout,
                maturity == null
                    ? words.atMaturityNoteNoDate
                    : words.atMaturityNote(dayWords(maturity)),
              ),
            if (known || editable) LivePayoutBox(counted),
          ],
        ),
        GroupCard(
          words.groupTerms,
          needed: true,
          children: [
            FactPair(
              _box(context, Fact.issuerType),
              _box(context, Fact.listingStatus),
              firstNote: _note(Fact.issuerType),
              secondNote: _note(Fact.listingStatus),
            ),
            gap,
            FactPair(
              _box(
                context,
                Fact.maturityDate,
                risk: counted.noEndDate ? RiskSign.noEndDate : null,
                alarm: hasEnded(counted, today),
              ),
              _box(context, Fact.creditDay),
              firstNote: _note(Fact.maturityDate),
              secondNote: _note(Fact.creditDay),
            ),
            gap,
            const DefaultHistory(),
            gap,
            SecurityBox(
              known || editable ? counted : null,
              hint: editable ? words.choose : null,
              needed: needed.contains(NeededBox.secured),
              own: own.has(Fact.secured),
              changed: isChanged(Fact.secured, site, own),
              note: _note(Fact.secured),
              unprotected: risk.has(RiskSign.unsecured),
              onEdit: editable
                  ? () => _editor.edit(context, Fact.secured).ignore()
                  : null,
            ),
            if (editable && !hasEnded(counted, today)) ...[
              gap,
              LiquidityBox(counted, quantity: () => typed.input.quantity),
            ],
          ],
        ),
      ],
    );
  }
}

class _Ratings extends StatelessWidget {
  const _Ratings(
    this.boxes, {
    required this.onEditRating,
    required this.onEditAgency,
  });

  final _Boxes boxes;
  final VoidCallback? onEditRating;
  final VoidCallback? onEditAgency;

  @override
  Widget build(BuildContext context) {
    final _Boxes(:words, :site, :own) = boxes;
    final typed = own.has(Fact.rating);
    return RatingBlock(
      boxes.known || typed ? boxes.counted : null,
      site: site,
      own: typed,
      changed: isChanged(Fact.rating, site, own),
      siteLine: boxes._note(Fact.rating),
      better: ownRatingIsBetter(site, own),
      empty: boxes.editable && !boxes.known,
      needed: boxes.needed,
      onEditRating: onEditRating,
      onEditAgency: onEditAgency,
      messages: boxes.known,
      words: words,
    );
  }
}
