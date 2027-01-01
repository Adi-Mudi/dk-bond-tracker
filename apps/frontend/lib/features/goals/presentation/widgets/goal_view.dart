import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/presentation/widgets/goal_parts.dart';
import 'package:app/l10n/app_localizations.dart';

/// Red: which months are over and below their target. The newest six have
/// their names.
class MissedMonths extends StatelessWidget {
  const MissedMonths(this.missed, {super.key});

  static const _named = 6;

  final List<GoalMonthRow> missed;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final earlier = math.max(0, missed.length - _named);
    final names = [for (final row in missed.skip(earlier)) monthOf(row.month)]
        .join(', ');
    return GoalMessage(
      words.goalMissedCount(missed.length),
      children: [
        Text(earlier == 0 ? names : words.goalEarlierMissed(earlier, names)),
      ],
    );
  }
}

/// Saved so far, and how many months reached their target.
class GoalHead extends StatelessWidget {
  const GoalHead(
    this.goal, {
    required this.now,
    required this.hidden,
    super.key,
  });

  final Goal goal;
  final GoalMonth now;
  final bool hidden;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final time = goal.isClosed
        ? null
        : goal.start.index > now.index
        ? words.goalStartsIn(monthOf(goal.start))
        : words.monthsLeft(math.max(0, goal.end.index - now.index));
    return AppCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: AppSpace.s,
            children: [
              Text(
                words.goalSaved,
                style: AppText.navCode.copyWith(color: AppColor.slate),
              ),
              GoalPill.state(words, goal.state),
            ],
          ),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: AppSpace.s,
            children: [
              AmountText(
                goal.saved,
                hidden: hidden,
                style: AppText.brand.copyWith(fontWeight: FontWeight.w700),
              ),
              if (time != null)
                Text(
                  time,
                  style: AppText.caption.copyWith(color: AppColor.slate),
                ),
            ],
          ),
          GoalRail(goal.progress),
          Text(
            words.goalMonthsDone(goal.completed, goal.totalMonths),
            style: AppText.help.copyWith(
              fontWeight: FontWeight.w700,
              color: goal.isClosed ? AppColor.slate : AppColor.success,
            ),
          ),
        ],
      ),
    );
  }
}

enum GoalMenuChoice { edit, archive }

/// Edit goal, Archive goal and Close. An archived goal has no Archive.
Future<GoalMenuChoice?> showGoalMenu(BuildContext context, Goal goal) {
  final words = AppLocalizations.of(context);
  return showModalBottomSheet<GoalMenuChoice>(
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
      Widget row(String text, GoalMenuChoice? choice) => DecoratedBox(
        decoration: const BoxDecoration(
          border: Border(top: BorderSide(color: AppColor.hairline)),
        ),
        child: TextButton(
          style: TextButton.styleFrom(
            foregroundColor: AppColor.ink,
            alignment: AlignmentDirectional.centerStart,
            padding: EdgeInsets.zero,
            minimumSize: const Size.square(AppSize.touch),
            tapTargetSize: MaterialTapTargetSize.shrinkWrap,
            textStyle: AppText.button,
            shape: const RoundedRectangleBorder(),
          ),
          onPressed: () => Navigator.pop(context, choice),
          child: Text(text),
        ),
      );
      return SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(
            AppSpace.m,
            12,
            AppSpace.m,
            AppSize.icon,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Semantics(
                header: true,
                child: Text(
                  goal.name,
                  style: AppText.body.copyWith(
                    fontWeight: FontWeight.w700,
                    height: 1.45,
                  ),
                ),
              ),
              const SizedBox(height: 10),
              row(words.goalEdit, GoalMenuChoice.edit),
              if (goal.state != GoalState.archived)
                row(words.goalArchive, GoalMenuChoice.archive),
              row(words.close, null),
            ],
          ),
        ),
      );
    },
  );
}
