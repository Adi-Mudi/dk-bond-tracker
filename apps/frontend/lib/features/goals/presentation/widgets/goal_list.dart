import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/presentation/widgets/goal_parts.dart';
import 'package:app/l10n/app_localizations.dart';

/// A goal in the list. The whole card opens it.
class GoalCard extends StatelessWidget {
  const GoalCard(
    this.goal, {
    required this.now,
    required this.hidden,
    required this.onOpen,
    super.key,
  });

  final Goal goal;
  final GoalMonth now;
  final bool hidden;
  final VoidCallback onOpen;

  /// The grey of a completed or an archived goal.
  static final Color _grey = Color.alphaBlend(
    AppColor.cardBand.withValues(alpha: 0.5),
    AppColor.canvas,
  );

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final closed = goal.isClosed;
    final ink = closed ? AppColor.slate : AppColor.ink;
    final quiet = AppText.caption.copyWith(color: AppColor.slate);
    final months = monthsOf(words, goal.start, goal.end);
    final left = math.max(0, goal.end.index - now.index);
    final name = Text(
      goal.name,
      style: AppText.message.copyWith(fontWeight: FontWeight.w700, color: ink),
    );
    final state = GoalPill.state(words, goal.state, dim: closed);
    final card = AppCard(
      color: closed ? _grey : AppColor.surface,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (largeLetters(context)) ...[
            name,
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: Padding(
                padding: const EdgeInsets.only(top: AppSpace.s),
                child: state,
              ),
            ),
          ] else
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              spacing: AppSpace.s,
              children: [
                Expanded(child: name),
                state,
              ],
            ),
          Text(
            closed
                ? months
                : words.goalMonthsLeft(months, words.monthsLeft(left)),
            style: quiet,
          ),
          const SizedBox(height: 10),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.end,
            spacing: AppSpace.s,
            runSpacing: AppSpace.s,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    words.goalSaved,
                    style: AppText.navCode.copyWith(color: AppColor.slate),
                  ),
                  AmountText(
                    goal.saved,
                    hidden: hidden,
                    style: AppText.heading.copyWith(
                      fontWeight: FontWeight.w700,
                      color: ink,
                    ),
                  ),
                ],
              ),
              if (!closed)
                goal.missed > 0
                    ? GoalPill(words.goalMissedCount(goal.missed), PillTone.bad)
                    : GoalPill(
                        words.goalMet(goal.completed, goal.totalMonths),
                        PillTone.good,
                      ),
            ],
          ),
          GoalRail(
            goal.progress,
            color: closed ? AppColor.cardLine : AppColor.accent,
          ),
          Row(
            children: [
              Expanded(
                child: AmountText(
                  goal.monthly,
                  hidden: hidden,
                  style: quiet,
                  around: words.goalMonthly,
                ),
              ),
              Icon(Icons.chevron_right, size: 21, color: AppColor.slate),
            ],
          ),
        ],
      ),
    );
    return MergeSemantics(
      child: Semantics(
        button: true,
        child: Stack(
          children: [
            card,
            Positioned.fill(
              child: Material(
                type: MaterialType.transparency,
                child: InkWell(
                  onTap: onOpen,
                  borderRadius: BorderRadius.circular(AppRadius.card),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// The first page before there is a goal.
class NoGoals extends StatelessWidget {
  const NoGoals({required this.onCreate, super.key});

  final VoidCallback onCreate;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final tiles = [
      _Tile(words.goalEmptyMonths, words.goalEmptyMonthsValue),
      _Tile(words.goalEmptySaved, amountOf(words, 0, hidden: false)),
      _Tile(words.goalEmptyOnTrack, '0'),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (largeLetters(context))
          Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: AppSpace.s,
            children: tiles,
          )
        else
          Row(
            spacing: AppSpace.s,
            children: [for (final tile in tiles) Expanded(child: tile)],
          ),
        const SizedBox(height: AppSpace.m),
        CustomPaint(
          foregroundPainter: const _Dashes(),
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 21, vertical: 31),
            decoration: BoxDecoration(
              color: AppColor.surface,
              borderRadius: BorderRadius.circular(AppRadius.card),
            ),
            child: Column(
              children: [
                Container(
                  padding: const EdgeInsets.all(AppSpace.m),
                  decoration: BoxDecoration(
                    color: AppColor.canvas,
                    shape: BoxShape.circle,
                    border: Border.all(color: AppColor.hairline),
                  ),
                  child: const Icon(
                    Icons.flag_outlined,
                    size: AppSize.iconAdd,
                    color: AppColor.accent,
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  words.goalEmptyTitle,
                  textAlign: TextAlign.center,
                  style: AppText.body.copyWith(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                Text(
                  words.goalEmptyText,
                  textAlign: TextAlign.center,
                  style: AppText.body.copyWith(color: AppColor.slate),
                ),
                const SizedBox(height: AppSpace.xs),
                GoalButton(words.goalCreateFirst, onTap: onCreate),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _Tile extends StatelessWidget {
  const _Tile(this.name, this.value);

  final String name;
  final String value;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: AppCard(
      inset: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(name, style: AppText.navCode.copyWith(color: AppColor.slate)),
          Text(
            value,
            style: AppText.heading.copyWith(fontWeight: FontWeight.w700),
          ),
        ],
      ),
    ),
  );
}

class _Dashes extends CustomPainter {
  const _Dashes();

  @override
  void paint(Canvas canvas, Size size) {
    final line = Path()
      ..addRRect(
        RRect.fromRectAndRadius(
          (Offset.zero & size).deflate(0.75),
          const Radius.circular(AppRadius.card),
        ),
      );
    final pen = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..color = AppColor.cardLine;
    for (final part in line.computeMetrics()) {
      for (var at = 0.0; at < part.length; at += 7) {
        canvas.drawPath(part.extractPath(at, at + 4), pen);
      }
    }
  }

  @override
  bool shouldRepaint(_Dashes old) => false;
}
