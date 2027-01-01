import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/page_look.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_bond_row.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';
import 'package:app/l10n/app_localizations.dart';

/// How many bonds are watched and how many have a lowered rating.
class StatTiles extends StatelessWidget {
  const StatTiles({required this.watching, required this.lowered, super.key});

  final int watching;
  final int lowered;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return FactPair(
      _Tile(words.statWatching, watching, words.bondsWatched(watching)),
      _Tile(
        words.statAlerts,
        lowered,
        words.ratingsLowered(lowered),
        red: lowered > 0,
      ),
    );
  }
}

class _Tile extends StatelessWidget {
  const _Tile(this.name, this.count, this.what, {this.red = false});

  final String name;
  final int count;
  final String what;
  final bool red;

  @override
  Widget build(BuildContext context) {
    final color = red ? AppColor.error : AppColor.slate;
    return MergeSemantics(
      child: AppCard(
        tone: red ? CardTone.danger : CardTone.plain,
        color: red ? AppColor.errorSoft : AppColor.surface,
        inset: const EdgeInsets.all(13),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(name, style: AppText.navCode.copyWith(color: color)),
            Wrap(
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: AppSpace.xs,
              children: [
                Text(
                  '$count',
                  style: AppText.title.copyWith(
                    color: red ? AppColor.error : AppColor.ink,
                  ),
                ),
                Text(what, style: AppText.caption.copyWith(color: color)),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

/// The red card of a lowered rating.
class AlertCard extends StatelessWidget {
  const AlertCard(
    this.alert, {
    required this.onDetails,
    required this.onDismiss,
    super.key,
  });

  final RatingAlert alert;
  final VoidCallback onDetails;
  final VoidCallback onDismiss;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final (title, rows) = words.ratingBox([alert.signal]);
    final heading = words.ratingDanger(title);
    return RedCard(
      children: [
        Semantics(
          container: true,
          label: spoken(
            [heading, words.critical, ?alert.company, ...rows].join('. '),
          ),
          excludeSemantics: true,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: AppSpace.xxs,
            children: [
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: AppSpace.s,
                children: [
                  RedTitle(heading),
                  TierTag(
                    words.critical,
                    color: AppColor.error,
                    background: AppColor.errorSoft,
                  ),
                ],
              ),
              if (alert.company case final name?)
                CompanyName(name, style: AppText.caption),
              for (final line in rows) Text(line, style: AppText.caption),
            ],
          ),
        ),
        RedActions(words.seeDetails, onAct: onDetails, onDismiss: onDismiss),
      ],
    );
  }
}

class TierTag extends StatelessWidget {
  const TierTag(
    this.text, {
    required this.color,
    required this.background,
    super.key,
  });

  final String text;
  final Color color;
  final Color background;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(
      horizontal: AppSpace.s,
      vertical: AppSpace.xxs,
    ),
    decoration: BoxDecoration(
      color: background,
      border: Border.all(color: color),
      borderRadius: BorderRadius.circular(AppRadius.sheet),
    ),
    child: Text(
      text,
      style: AppText.micro.copyWith(color: color, fontWeight: FontWeight.w600),
    ),
  );
}

/// The watched bonds of one company; the engine sorts them.
class CompanyCard extends StatelessWidget {
  const CompanyCard(
    this.bonds, {
    required this.onDetails,
    required this.onFill,
    required this.onShare,
    super.key,
  });

  final List<WatchedBond> bonds;
  final ValueChanged<String> onDetails;
  final ValueChanged<String> onFill;
  final ValueChanged<String> onShare;

  /// Older data may hold two bonds of one company.
  List<(String, List<WatchedBond>)> get _isins {
    final rows = <String, List<WatchedBond>>{};
    for (final bond in bonds) {
      (rows[bond.isin] ??= []).add(bond);
    }
    return [for (final MapEntry(:key, :value) in rows.entries) (key, value)];
  }

  static WatchedBond _worst(List<WatchedBond> bonds) =>
      bonds.reduce((a, b) => b.tier.index < a.tier.index ? b : a);

  /// Why the card has its tag; without a reason, how many brokers.
  static String? _note(AppLocalizations words, List<WatchedBond> bonds) {
    final worst = _worst(bonds);
    if (worst.ratingLowered) return words.riskLowered;
    return switch ((worst.tier, worst.daysLeft)) {
      (_, final days?) when days < 0 => switch (worst.maturityDate) {
        final day? => words.watchEnded(dayWords(day)),
        null => words.riskEnded,
      },
      (BondTier.maturing, final days?) => words.endsIn(days),
      _ => bonds.length > 1 ? words.brokers(bonds.length) : null,
    };
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final worst = _worst(bonds);
    final (name, color, background) = switch (worst.tier) {
      BondTier.danger => (words.tierDanger, AppColor.error, AppColor.errorSoft),
      BondTier.maturing => (
        words.tierMaturing,
        AppColor.warning,
        AppColor.warningSoft,
      ),
      BondTier.watching => (
        words.tierWatching,
        AppColor.success,
        AppColor.successSoft,
      ),
      BondTier.matured => (words.tierMatured, AppColor.slate, AppColor.canvas),
    };
    // TalkBack opens Details with the rows; a tap beside them helps the eye.
    return GestureDetector(
      excludeFromSemantics: true,
      onTap: () => onDetails(bonds.first.id),
      child: _card(words, worst, (name, color, background)),
    );
  }

  Widget _card(
    AppLocalizations words,
    WatchedBond worst,
    (String, Color, Color) tag,
  ) {
    final (name, color, background) = tag;
    final isDim = worst.tier == BondTier.matured;
    return AppCard(
      color: isDim ? endedCard : AppColor.surface,
      tone: worst.tier == BondTier.danger
          ? CardTone.dangerWithEdge
          : CardTone.plain,
      child: OverhangHost(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // The name with its tags is one piece for a screen reader; the sign
            // that copies is a button of its own.
            Semantics(
              container: true,
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                spacing: AppSpace.s,
                children: [
                  Expanded(
                    child: switch (worst.company) {
                      final name? => Align(
                        alignment: AlignmentDirectional.centerStart,
                        heightFactor: 1,
                        child: CopyTag.company(
                          name,
                          worst.isin,
                          isDim: isDim,
                          letters: AppText.button,
                          isTight: true,
                        ),
                      ),
                      null => Text(
                        words.companyMissing,
                        style: AppText.button.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    },
                  ),
                  if (bonds.any((bond) => bond.hasNews))
                    TierTag(
                      words.newTag,
                      color: AppColor.isin,
                      background: AppColor.isinSoft,
                    ),
                  TierTag(name, color: color, background: background),
                ],
              ),
            ),
            for (final (isin, rows) in _isins) ...[
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: AppSpace.xs,
                children: [
                  IsinRow(
                    isin,
                    onShare: () => onShare(rows.first.id),
                    shareName: words.shareOf(isin),
                    isDim: isDim,
                  ),
                  if (_note(words, rows) case final note?)
                    Text(
                      note,
                      style: AppText.caption.copyWith(color: AppColor.slate),
                    ),
                ],
              ),
              for (final (at, bond) in rows.indexed) ...[
                if (at > 0) const SizedBox(height: AppSpace.s),
                if (bond.missing.isNotEmpty)
                  _Missing(bond, onFill: () => onFill(bond.id)),
                BondRow(
                  bond,
                  onDetails: () => onDetails(bond.id),
                  isDim: isDim,
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }
}

/// A bond that was saved before all boxes were needed.
class _Missing extends StatelessWidget {
  const _Missing(this.bond, {required this.onFill});

  final WatchedBond bond;
  final VoidCallback onFill;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpace.s),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          MessageBox.rows(
            tone: MessageTone.caution,
            title: words.detailsMissing(bond.missing.length),
            rows: [words.boxNames(bond.missing)],
          ),
          TextButton(
            style: TextButton.styleFrom(
              foregroundColor: AppColor.accent,
              minimumSize: const Size.square(AppSize.touch),
            ),
            onPressed: onFill,
            child: Text(
              words.fillIn,
              semanticsLabel: words.fillInOf(
                bond.isin,
                bond.broker ?? words.noBroker,
              ),
              style: AppText.button.copyWith(fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }
}
