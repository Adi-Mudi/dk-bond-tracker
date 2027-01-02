import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_data.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/windows.dart';
import 'package:app/l10n/app_localizations.dart';

/// The goal of the bond, or the list to choose one.
class GoalCard extends ReadingWidget {
  const GoalCard(
    this.page, {
    super.key,
    required this.goals,
    required this.money,
    required this.onGoal,
    required this.onGoals,
  });

  final BondPage page;
  final List<OpenGoal> goals;
  final Money money;
  final ValueChanged<String> onGoal;
  final VoidCallback onGoals;

  static (String, Tone) _state(AppLocalizations words, GoalState state) =>
      switch (state) {
        GoalState.archived => (words.portfolioGoalArchived, Tone.grey),
        GoalState.completed => (words.portfolioGoalCompleted, Tone.grey),
        GoalState.behind => (words.portfolioGoalBehind, Tone.red),
        GoalState.dueSoon => (words.portfolioGoalDueSoon, Tone.amber),
        GoalState.onTrack => (words.portfolioGoalOnTrack, Tone.green),
      };

  /// Two goals of the same name show their months.
  String _nameOf(AppLocalizations words, OpenGoal goal) {
    final name = goal.name.toLowerCase();
    return goals.where((one) => one.name.toLowerCase() == name).length > 1
        ? words.portfolioGoalMonths(
            goal.name,
            monthWords(goal.from),
            monthWords(goal.to),
          )
        : goal.name;
  }

  Future<void> _link(
    BuildContext context,
    StateReader ref,
    OpenGoal goal,
  ) async {
    final words = AppLocalizations.of(context);
    final store = ref.read(portfolioRepositoryProvider);
    final key = store.newKey();
    // The company stands in the question as a sign that can be copied.
    const sign = '\uFFFC';
    final ask = words.portfolioLinkAsk(sign, goal.name);
    final at = ask.indexOf(sign);
    final (before, after) = (ask.substring(0, at), ask.substring(at + 1));
    var isRefused = false;
    final done = await askFirst(
      context,
      title: Text.rich(
        TextSpan(
          children: [
            TextSpan(text: before),
            WidgetSpan(
              alignment: PlaceholderAlignment.middle,
              // The sentence enlarges what stands in it.
              child: MediaQuery.withNoTextScaling(
                child: CopyTag.company(
                  page.bond.company,
                  page.bond.isin,
                  size: NameSize.sheet,
                ),
              ),
            ),
            TextSpan(text: after),
          ],
        ),
        style: PortfolioText.heading,
      ),
      yes: words.portfolioLinkYes,
      busy: words.portfolioLinking,
      failed: words.portfolioLinkFailed,
      onYes: () async {
        final done = await store.linkGoal(page.bond.id, goal.id, key: key);
        isRefused = !done;
        return done;
      },
    );
    if (!context.mounted) return;
    if (!(done ?? false)) {
      // The goal can be closed, or the bond linked already.
      if (isRefused) ref.invalidate(bondPageProvider(page.bond.id));
      return;
    }
    reloadPortfolio(ref);
    ref.read(toastProvider.notifier).show(words.portfolioLinked);
  }

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(words.portfolioGoalLabel),
        if (page.goal case final goal?)
          OpenBox(
            onTap: () => onGoal(goal.id),
            left: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(goal.name, style: PortfolioText.helpBold),
                Text(
                  words.portfolioSavedSoFar(money(goal.savedMinor)),
                  style: PortfolioText.hint,
                ),
              ],
            ),
            right: switch (_state(words, goal.state)) {
              (final text, final tone) => Pill(text, tone),
            },
          )
        else if (goals.isEmpty) ...[
          const SizedBox(height: AppSpace.s),
          Text(words.portfolioNoOpenGoal, style: PortfolioText.body),
          const SizedBox(height: AppSpace.s),
          WideButton(words.portfolioGoToGoals, isMain: false, onTap: onGoals),
        ] else ...[
          const SizedBox(height: AppSpace.s),
          ChoiceBox(
            name: words.portfolioFilterGoal,
            text: words.portfolioAttachGoal,
            choices: [for (final goal in goals) (goal, _nameOf(words, goal))],
            onChosen: (goal) => _link(context, ref, goal).ignore(),
          ),
          const SizedBox(height: 5),
          Text(words.portfolioLinkOnce, style: PortfolioText.hint),
        ],
      ],
    );
  }
}
