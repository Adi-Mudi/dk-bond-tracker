import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/changed_values.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/domain/usecases/value_per_unit.dart';
import 'package:app/features/watchlist/presentation/state/edit_drafts.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_menu.dart';
import 'package:app/features/watchlist/presentation/widgets/coming_soon.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_sources.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_box.dart';
import 'package:app/features/watchlist/presentation/widgets/payout_box.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_block.dart';
import 'package:app/features/watchlist/presentation/widgets/remove_window.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/features/watchlist/presentation/widgets/security_box.dart';
import 'package:app/features/watchlist/presentation/widgets/share_sheet.dart';
import 'package:app/l10n/app_localizations.dart';

/// Everything about one saved bond.
class BondDetails extends ConsumerWidget {
  const BondDetails(this.id, {super.key});

  final String id;

  Future<void> _menu(
    BuildContext context,
    WidgetRef ref,
    SavedBond bond,
  ) async {
    final chosen = await showBondMenu(context, bond.isin);
    if (!context.mounted) return;
    switch (chosen) {
      case BondAction.edit:
        ref.read(watchlistPlaceProvider.notifier).edit();
      case BondAction.remove:
        final gone = await showRemoveWindow(context, bond);
        if (!gone) return;
        ref.read(editDraftsProvider).forget(id);
        ref.read(watchlistPlaceProvider.notifier).back();
        await ref.read(ledgerProvider.notifier).read();
      case null:
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final words = AppLocalizations.of(context);
    final loaded = ref.watch(savedBondProvider(id));
    final bond = loaded.value;
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(
        AppSpace.m,
        AppSpace.s,
        AppSpace.m,
        AppSpace.l,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 600),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: 12,
            children: [
              _Head(
                bond,
                onBack: ref.read(watchlistPlaceProvider.notifier).back,
                onMenu: bond == null
                    ? null
                    : () => _menu(context, ref, bond).ignore(),
              ),
              if (loaded.hasError)
                ProblemStrip(
                  title: words.bondFailed,
                  text: words.loadFailedHelp,
                  onAgain: () => ref.invalidate(savedBondProvider(id)),
                )
              else if (bond == null)
                const LoadingCards(count: 2)
              else
                Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  spacing: AppCard.gap,
                  children: [
                    _Section(children: [_rating(words, bond)]),
                    _Facts(bond),
                    _Plan(bond.input),
                    _Section(
                      children: [
                        _Title(words.comingSoonTitle),
                        SoonRow(words.soonInterest, words.soonInterestHelp),
                        SoonRow(words.soonBrokers, words.soonBrokersHelp),
                        SoonRow(words.soonCoupon, words.soonCouponHelp),
                      ],
                    ),
                    SoonButton(words.moveToPortfolio),
                  ],
                ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _rating(AppLocalizations words, SavedBond bond) => RatingBlock(
    bond.own.over(bond.site),
    site: bond.site,
    words: words,
    own: bond.own.has(Fact.rating),
    changed: isChanged(Fact.rating, bond.site, bond.own),
    siteLine: TypedNote.of(words, Fact.rating, bond),
    better: ownRatingIsBetter(bond.site, bond.own),
  );
}

class _Head extends StatelessWidget {
  const _Head(this.bond, {required this.onBack, required this.onMenu});

  final SavedBond? bond;
  final VoidCallback onBack;
  final VoidCallback? onMenu;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final known = bond;
    return Row(
      children: [
        IconButton(
          onPressed: onBack,
          tooltip: words.back,
          constraints: const BoxConstraints.tightFor(
            width: AppSize.touch,
            height: AppSize.touch,
          ),
          color: AppColor.accent,
          icon: const Icon(Icons.arrow_back),
        ),
        Expanded(
          child: known == null
              ? const SizedBox.shrink()
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Semantics(
                      header: true,
                      child: Text(
                        known.own.company ??
                            known.site.company ??
                            words.companyMissing,
                        style: AppText.messageStrong,
                      ),
                    ),
                    ?TypedNote.of(words, Fact.company, known),
                    IsinRow(
                      known.isin,
                      onShare: () => showShareSheet(context, known.id).ignore(),
                      shareName: words.shareOf(known.isin),
                    ),
                    Text(
                      known.input.broker ?? words.noBroker,
                      style: AppText.caption.copyWith(color: AppColor.slate),
                    ),
                  ],
                ),
        ),
        IconButton(
          onPressed: onMenu,
          tooltip: words.bondMenu,
          constraints: const BoxConstraints.tightFor(
            width: AppSize.touch,
            height: AppSize.touch,
          ),
          color: AppColor.accent,
          icon: const Icon(Icons.more_vert),
        ),
      ],
    );
  }
}

class _Section extends StatelessWidget {
  const _Section({required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) => AppCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: children,
    ),
  );
}

class _Title extends StatelessWidget {
  const _Title(this.text);

  final String text;

  @override
  Widget build(BuildContext context) => Semantics(
    header: true,
    child: Text(
      text,
      style: AppText.button.copyWith(fontWeight: FontWeight.w600),
    ),
  );
}

/// Under a fact where the owner typed something else (FE-D-43).
class TypedNote extends StatelessWidget {
  const TypedNote(this.website, {super.key});

  static Widget? of(AppLocalizations words, Fact fact, SavedBond bond) {
    if (!isChanged(fact, bond.site, bond.own)) return null;
    final told = siteText(words, fact, bond.site);
    return told == null ? null : TypedNote(told);
  }

  final String website;

  @override
  Widget build(BuildContext context) => Text(
    AppLocalizations.of(context).typedWebsite(website),
    style: AppText.caption.copyWith(color: AppColor.warning),
  );
}

class _Line extends StatelessWidget {
  const _Line(
    this.name,
    this.value, {
    this.hidden = false,
    this.tag,
    this.color,
  });

  final String name;
  final String? value;
  final bool hidden;

  /// Under the value.
  final Widget? tag;

  /// Of the value, when it is a risk.
  final Color? color;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return MergeSemantics(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        spacing: AppSpace.s,
        children: [
          Expanded(
            child: Text(
              name,
              style: AppText.help.copyWith(color: AppColor.slate),
            ),
          ),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              spacing: AppSpace.xxs,
              children: [
                Text(
                  value == null
                      ? '—'
                      : hidden
                      ? words.amountDots
                      : value!,
                  semanticsLabel: value == null
                      ? words.factMissing
                      : hidden
                      ? words.amountHidden
                      : null,
                  textAlign: TextAlign.end,
                  style: AppText.help.copyWith(
                    color: color,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                ?tag,
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Facts extends ConsumerWidget {
  const _Facts(this.bond);

  final SavedBond bond;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final words = AppLocalizations.of(context);
    final BondFacts facts = bond.own.over(bond.site);
    final coupon = facts.couponPercent;
    final couponText = words.couponText(facts);
    List<Widget> lines(
      String name,
      Fact fact, {
      Color? color,
      String? value,
      Widget? tag,
    }) => [
      _Line(
        name,
        value ?? factText(words, fact, facts),
        color: color,
        tag: tag,
      ),
      ?TypedNote.of(words, fact, bond),
    ];
    // The cover belongs to the website's word, not to an own one.
    final cover = bond.own.has(Fact.secured) ? null : coverStep(facts);
    return _Section(
      children: [
        _Title(words.bondFacts),
        BuyerNotes(facts, noEndDate: facts.noEndDate || bond.site.noEndDate),
        ...lines(
          words.coupon,
          Fact.coupon,
          color: couponText == null ? null : AppColor.warning,
          value: coupon == null || coupon == 0
              ? null
              : words.percentValue(percent(coupon)),
        ),
        if (couponText != null) CarefulNote(couponText),
        for (final (name, fact) in [
          (words.faceValue, Fact.faceValue),
          (words.factPayoutCycle, Fact.payoutCycle),
        ])
          ...lines(name, fact),
        PayoutBox(
          bond.plan,
          payoutCycle: facts.payoutCycle,
          noCoupon: isZeroCoupon(facts),
        ),
        for (final (name, fact) in [
          (words.factIssuerType, Fact.issuerType),
          (words.factListingStatus, Fact.listingStatus),
          (words.factMaturityDate, Fact.maturityDate),
          (words.factCreditDay, Fact.creditDay),
        ])
          ...lines(
            name,
            fact,
            color: fact == Fact.maturityDate && facts.noEndDate
                ? AppColor.error
                : null,
          ),
        ...lines(
          words.factSecured,
          Fact.secured,
          color: facts.secured == false ? AppColor.error : null,
          tag: cover == null
              ? null
              : CoverTag(cover, facts.assetCover?.percent),
        ),
        if (cover == CoverStep.low)
          RiskNote(RiskSign.lowCover, words.riskLowCover),
        if (!hasEnded(facts, ref.watch(indiaDayProvider)))
          LiquidityBox(facts, saved: true, quantity: () => bond.input.quantity),
        if (FactSourcesLine.isKnown(bond.site))
          FactSourcesLine(bond.site, bond.own),
      ],
    );
  }
}

class _Plan extends ConsumerWidget {
  const _Plan(this.input);

  final OwnerInput input;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final words = AppLocalizations.of(context);
    final hidden = ref.watch(
      frameProvider.select((frame) => frame.amountsHidden),
    );
    final OwnerInput(:expectedYield, :targetMinor, :quantity, :note) = input;
    final perUnit = targetMinor == null || quantity == null
        ? null
        : valuePerUnit(typedRupees(targetMinor), '$quantity');
    return _Section(
      children: [
        _Title(words.yourPlan),
        _Line(
          words.expectedYieldRow,
          expectedYield == null
              ? null
              : words.percentValue(percent(expectedYield)),
        ),
        _Line(
          words.targetInvestedRow,
          targetMinor == null ? null : rupees(targetMinor),
          hidden: hidden,
        ),
        _Line(
          words.plannedQuantity,
          quantity == null ? null : typedRupees(quantity * 100),
        ),
        _Line(words.valuePerUnit, switch (perUnit) {
          null => null,
          0 => words.valueBelow(rupees(1)),
          final value => rupees(value),
        }, hidden: hidden),
        _Line(words.sourceNote, note),
      ],
    );
  }
}
