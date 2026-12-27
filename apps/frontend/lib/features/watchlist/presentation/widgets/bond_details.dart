import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/core/widgets/sheet_header.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/domain/usecases/value_per_unit.dart';
import 'package:app/features/watchlist/presentation/state/edit_drafts.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/coming_soon.dart';
import 'package:app/features/watchlist/presentation/widgets/default_history.dart';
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
    final chosen = await _showMenu(context, bond.isin);
    if (!context.mounted) return;
    switch (chosen) {
      case _Action.edit:
        ref.read(watchlistPlaceProvider.notifier).edit();
      case _Action.remove:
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
              else ...[
                _Card(children: [_rating(words, bond)]),
                _Facts(bond),
                FactSourcesLine(bond.site, bond.own),
                _Plan(bond.input),
                _Card(
                  children: [
                    _Title(words.comingSoonTitle),
                    SoonRow(words.soonInterest, words.soonInterestHelp),
                    SoonRow(words.soonBrokers, words.soonBrokersHelp),
                    SoonRow(words.soonCoupon, words.soonCouponHelp),
                  ],
                ),
              ],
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

class _Card extends StatelessWidget {
  const _Card({required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(AppSpace.m),
    decoration: BoxDecoration(
      color: AppColor.surface,
      border: Border.all(color: AppColor.hairline),
      borderRadius: BorderRadius.circular(AppRadius.card),
    ),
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

class _Line extends StatelessWidget {
  const _Line(this.name, this.value, {this.hidden = false, this.tag});

  final String name;
  final String? value;
  final bool hidden;

  /// Under the value.
  final Widget? tag;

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
                  style: AppText.help.copyWith(fontWeight: FontWeight.w600),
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
    // The cover belongs to the website's word, not to an own one.
    final cover = bond.own.has(Fact.secured) ? null : coverStep(facts);
    return _Card(
      children: [
        _Title(words.bondFacts),
        BuyerNotes(facts),
        _Line(
          words.coupon,
          coupon == null ? null : words.percentValue(percent(coupon)),
        ),
        for (final (name, fact) in [
          (words.faceValue, Fact.faceValue),
          (words.factPayoutCycle, Fact.payoutCycle),
        ])
          _Line(name, factText(words, fact, facts)),
        PayoutBox(bond.plan, payoutCycle: facts.payoutCycle),
        for (final (name, fact) in [
          (words.factIssuerType, Fact.issuerType),
          (words.factListingStatus, Fact.listingStatus),
          (words.factMaturityDate, Fact.maturityDate),
          (words.factCreditDay, Fact.creditDay),
        ])
          _Line(name, factText(words, fact, facts)),
        _Line(
          words.factSecured,
          factText(words, Fact.secured, facts),
          tag: cover == null
              ? null
              : CoverTag(cover, facts.assetCover?.percent),
        ),
        if (cover == CoverStep.low)
          RiskNote(RiskSign.lowCover, words.riskLowCover),
        if (!hasEnded(facts, ref.watch(indiaDayProvider)))
          LiquidityBox(facts, saved: true, quantity: () => bond.input.quantity),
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
    return _Card(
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

enum _Action { edit, remove }

Future<_Action?> _showMenu(BuildContext context, String isin) =>
    showModalBottomSheet<_Action>(
      context: context,
      useRootNavigator: true,
      isScrollControlled: true,
      backgroundColor: AppColor.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(AppRadius.sheet),
        ),
      ),
      builder: (context) {
        final words = AppLocalizations.of(context);
        return SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                SheetHeader(isin, child: IsinTag(isin)),
                ListTile(
                  minTileHeight: AppSize.touch,
                  enabled: false,
                  title: Text(
                    words.viewHistory,
                    style: AppText.button.copyWith(color: AppColor.slate),
                  ),
                  trailing: SoonChip(words.comingSoon),
                ),
                ListTile(
                  minTileHeight: AppSize.touch,
                  title: Text(words.editTarget, style: AppText.button),
                  onTap: () => Navigator.pop(context, _Action.edit),
                ),
                ListTile(
                  minTileHeight: AppSize.touch,
                  title: Text(
                    words.removeBond,
                    style: AppText.button.copyWith(color: AppColor.error),
                  ),
                  onTap: () => Navigator.pop(context, _Action.remove),
                ),
              ],
            ),
          ),
        );
      },
    );
