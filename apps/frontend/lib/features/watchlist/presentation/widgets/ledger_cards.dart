import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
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
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: red ? AppColor.errorSoft : AppColor.surface,
          border: Border.all(
            color: red
                ? AppColor.error.withValues(alpha: 0.4)
                : AppColor.hairline,
          ),
          borderRadius: BorderRadius.circular(AppRadius.card),
        ),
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
              for (final line in [?alert.company, ...rows])
                Text(line, style: AppText.caption),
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
      (_, final days?) when days < 0 => words.riskEnded,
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
    final danger = worst.tier == BondTier.danger;
    return ClipRRect(
      borderRadius: BorderRadius.circular(AppRadius.card),
      child: CustomPaint(
        foregroundPainter: danger ? const _RedEdge() : null,
        child: Container(
          padding: const EdgeInsets.all(AppSpace.m),
          decoration: BoxDecoration(
            color: AppColor.surface,
            border: Border.all(color: AppColor.hairline),
            borderRadius: BorderRadius.circular(AppRadius.card),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              MergeSemantics(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  spacing: AppSpace.xxs,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      spacing: AppSpace.s,
                      children: [
                        Expanded(
                          child: Text(
                            worst.company ?? words.companyMissing,
                            style: AppText.button.copyWith(
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                        TierTag(name, color: color, background: background),
                      ],
                    ),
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
                  BondRow(bond, onDetails: () => onDetails(bond.id)),
                ],
              ],
            ],
          ),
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

class _RedEdge extends CustomPainter {
  const _RedEdge();

  @override
  void paint(Canvas canvas, Size size) => canvas.drawRect(
    Rect.fromLTWH(0, 0, 5, size.height),
    Paint()..color = AppColor.error,
  );

  @override
  bool shouldRepaint(_RedEdge old) => false;
}
