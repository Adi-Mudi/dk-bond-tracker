import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/state/edit_drafts.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/move_desk.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_menu.dart';
import 'package:app/features/watchlist/presentation/widgets/coming_soon.dart';
import 'package:app/features/watchlist/presentation/widgets/details_parts.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/features/watchlist/presentation/widgets/remove_window.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/features/watchlist/presentation/widgets/saved_groups.dart';
import 'package:app/features/watchlist/presentation/widgets/share_sheet.dart';
import 'package:app/l10n/app_localizations.dart';

/// Everything about one saved bond.
class BondDetails extends ReadingWidget {
  const BondDetails(this.id, {super.key});

  final String id;

  Future<void> _menu(
    BuildContext context,
    StateReader ref,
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
        ref.read(moveDraftsProvider).forget(id);
        if (ref.read(moveDetourProvider) == id) {
          ref.read(moveDetourProvider.notifier).end();
        }
        ref.read(watchlistPlaceProvider.notifier).back();
        await ref.read(ledgerProvider.notifier).read();
      case null:
    }
  }

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final loaded = ref.watch(savedBondProvider(id));
    ref.watch(changesSeenProvider(id));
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
                ..._notes(words, bond, ref.watch(indiaDayProvider)),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  spacing: AppCard.gap,
                  children: [
                    SavedGroups(bond),
                    DetailsSection(
                      children: [
                        DetailsTitle(words.comingSoonTitle),
                        SoonRow(words.soonInterest, words.soonInterestHelp),
                        SoonRow(words.soonBrokers, words.soonBrokersHelp),
                        SoonRow(words.soonCoupon, words.soonCouponHelp),
                      ],
                    ),
                    FilledButton(
                      onPressed: () =>
                          ref.read(watchlistPlaceProvider.notifier).move(id),
                      child: Text(
                        words.moveToPortfolio,
                        textAlign: TextAlign.center,
                      ),
                    ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

List<Widget> _notes(AppLocalizations words, SavedBond bond, DateTime today) {
  final facts = bond.own.over(bond.site);
  final noEndDate = facts.noEndDate || bond.site.noEndDate;
  return [
    if (hasEnded(facts, today))
      MessageBox.rows(
        tone: MessageTone.danger,
        title: words.endedNote(dayWords(facts.maturityDate!)),
      ),
    if (BuyerNotes.isNeeded(facts, noEndDate: noEndDate))
      BuyerNotes(facts, noEndDate: noEndDate),
  ];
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
    return OverhangHost(
      child: Row(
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
                        child: switch (known.own.company ??
                            known.site.company) {
                          final name? => CopyTag.company(
                            name,
                            known.isin,
                            letters: AppText.messageStrong,
                            isTight: true,
                          ),
                          null => Text(
                            words.companyMissing,
                            style: AppText.messageStrong,
                          ),
                        },
                      ),
                      IsinRow(
                        known.isin,
                        onShare: () =>
                            showShareSheet(context, known.id).ignore(),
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
      ),
    );
  }
}
