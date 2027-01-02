import 'package:flutter/material.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/usecases/this_month.dart';
import 'package:app/features/goals/presentation/state/goal_archive.dart';
import 'package:app/features/goals/presentation/state/goal_form.dart';
import 'package:app/features/goals/presentation/state/goals_place.dart';
import 'package:app/features/goals/presentation/state/goals_reading.dart';
import 'package:app/features/goals/presentation/widgets/goal_bars.dart';
import 'package:app/features/goals/presentation/widgets/goal_form.dart';
import 'package:app/features/goals/presentation/widgets/goal_list.dart';
import 'package:app/features/goals/presentation/widgets/goal_loading.dart';
import 'package:app/features/goals/presentation/widgets/goal_parts.dart';
import 'package:app/features/goals/presentation/widgets/goal_table.dart';
import 'package:app/features/goals/presentation/widgets/goal_view.dart';
import 'package:app/features/goals/presentation/widgets/linked_bonds.dart';
import 'package:app/l10n/app_localizations.dart';

/// Move to Portfolio waits while the owner makes a goal for it.
typedef WaitingMove = ({
  VoidCallback onBack,

  /// The id of a goal that was made meanwhile.
  ValueChanged<String> onSaved,
});

/// The Goals tab: the list, the form and one goal.
class GoalsPage extends ReadingStatefulWidget {
  const GoalsPage({
    required this.onBond,
    required this.onPortfolio,
    required this.onSync,
    this.move,
    super.key,
  });

  /// Opens the page of a bought bond.
  final ValueChanged<String> onBond;
  final VoidCallback onPortfolio;

  /// The Sync of the top bar, for Try again.
  final VoidCallback onSync;
  final WaitingMove? move;

  @override
  ReadingState<GoalsPage> createState() => _GoalsPageState();
}

class _GoalsPageState extends ReadingState<GoalsPage> {
  /// Back from a goal finds the list where it was.
  double _listAt = 0;
  bool _seen = false;
  bool _syncFailed = false;

  /// A bond or a payment can change on another tab, so the page reads again
  /// each time it is opened.
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final seen = TickerMode.valuesOf(context).enabled;
    if (seen && !_seen) Future.microtask(_read).ignore();
    _seen = seen;
  }

  void _read() {
    if (!mounted) return;
    ref.read(goalListProvider.notifier).read().ignore();
    if (ref.read(goalsPlaceProvider).goalId != null) {
      ref.read(goalPageProvider.notifier).read().ignore();
    }
  }

  void _syncChanged(SyncStatus status) {
    final failed = status == SyncStatus.failed && _seen;
    if (failed != _syncFailed) setState(() => _syncFailed = failed);
  }

  Future<void> _menu(Goal goal) async {
    final choice = await showGoalMenu(context, goal);
    if (!mounted) return;
    switch (choice) {
      case GoalMenuChoice.edit:
        ref.read(goalFormProvider.notifier).edit(goal);
        ref.read(goalsPlaceProvider.notifier).edit();
      case GoalMenuChoice.archive:
        ref
            .read(goalArchiveProvider.notifier)
            .archive(goal.id, AppLocalizations.of(context))
            .ignore();
      case null:
    }
  }

  @override
  Widget build(BuildContext context) {
    final place = ref.watch(goalsPlaceProvider);
    ref
      ..listen(goalsPlaceProvider, (was, now) {
        if (was?.visit != now.visit) _listAt = 0;
        if (_syncFailed) setState(() => _syncFailed = false);
      })
      ..listen(
        frameProvider.select((frame) => frame.sync),
        (_, status) => _syncChanged(status),
      );
    final now = thisMonth(ref.watch(goalsClockProvider)());
    final hidden = ref.watch(
      frameProvider.select((frame) => frame.amountsHidden),
    );
    return DefaultTextStyle.merge(
      style: const TextStyle(
        height: 1.45,
        leadingDistribution: TextLeadingDistribution.even,
      ),
      child: Stack(
        children: [
          Positioned.fill(
            child: switch (place.view) {
              GoalsView.list => _list(place.visit, now, hidden: hidden),
              GoalsView.form => _form(place.goalId, hidden: hidden),
              GoalsView.goal => _goal(now, hidden: hidden),
            },
          ),
          Positioned(
            left: AppSpace.m,
            right: AppSpace.m,
            // Above the round button, which the form does not have.
            bottom: place.view == GoalsView.form
                ? 12
                : AppSize.fabBottom - AppSize.bar + 56 + AppSpace.s,
            child: const _Line(),
          ),
        ],
      ),
    );
  }

  /// What stands first on every page of this tab.
  List<Widget> _first(AppLocalizations words) => [
    if (_syncFailed) _syncNote(words),
    if (widget.move case final move?)
      GoalMessage(
        words.goalMoveWaits,
        sign: false,
        warning: true,
        children: [GoalButton(words.goalBackToMove, onTap: move.onBack)],
      ),
  ];

  Widget _syncNote(AppLocalizations words) {
    final since = ref.read(frameProvider).sinceSync;
    return GoalProblem(
      title: words.goalSyncFailed,
      text: since == null
          ? words.goalSyncFailedFirst
          : words.goalSyncFailedHelp(
              dayWords(
                indiaDay(ref.read(goalsClockProvider)().subtract(since)),
              ),
            ),
      onAgain: widget.onSync,
      onDismiss: () => setState(() => _syncFailed = false),
    );
  }

  Widget _list(int visit, GoalMonth now, {required bool hidden}) {
    final words = AppLocalizations.of(context);
    final list = ref.watch(goalListProvider);
    final store = ref.read(goalListProvider.notifier);
    final places = ref.read(goalsPlaceProvider.notifier);
    final started = ref.watch(goalFormProvider.select((form) => form.started));
    final goals = list.failed ? null : list.value;
    return Column(
      children: [
        GoalTabs(
          list: goals == null
              ? words.goalTabList
              : words.goalTabListCount(goals.length),
          form: goals == null
              ? words.goalTabForm
              : words.goalTabFormCount(started ? 1 : 0),
          onForm: places.newGoal,
        ),
        Expanded(
          child: GoalScroll(
            key: ValueKey(visit),
            start: _listAt,
            onMoved: (at) => _listAt = at,
            cards: [
              if (goals != null)
                for (final goal in goals)
                  Padding(
                    padding: const EdgeInsets.only(bottom: AppCard.gap),
                    child: GoalCard(
                      goal,
                      now: now,
                      hidden: hidden,
                      onOpen: () => places.goal(goal.id),
                    ),
                  ),
            ],
            children: [
              ..._first(words),
              if (list.failed)
                GoalProblem(
                  title: words.goalListFailed,
                  text: words.goalListFailedHelp,
                  onAgain: () => store.read().ignore(),
                  onDismiss: store.dismiss,
                )
              else if (list.isDismissed)
                _again(words, store)
              else if (goals == null)
                const LoadingGoals()
              else if (goals.isEmpty)
                NoGoals(onCreate: places.newGoal),
            ],
          ),
        ),
      ],
    );
  }

  /// What stays when an error is sent away and nothing was read yet.
  Widget _again(AppLocalizations words, Reading<Object> store) => GoalButton(
    words.tryAgain,
    white: true,
    above: 0,
    onTap: () => store.read().ignore(),
  );

  Widget _form(String? id, {required bool hidden}) {
    final words = AppLocalizations.of(context);
    void back() => ref.read(goalsPlaceProvider.notifier).back();
    return Column(
      children: [
        GoalBackBar(id == null ? words.goalNew : words.goalEdit, onBack: back),
        Expanded(
          child: GoalForm(
            key: ValueKey(id),
            id: id,
            hidden: hidden,
            onCancel: back,
            onSaved: widget.move?.onSaved,
            before: _first(words),
          ),
        ),
      ],
    );
  }

  Widget _goal(GoalMonth now, {required bool hidden}) {
    final words = AppLocalizations.of(context);
    final page = ref.watch(goalPageProvider);
    final store = ref.read(goalPageProvider.notifier);
    final detail = page.failed ? null : page.value;
    return Column(
      children: [
        GoalBackBar(
          detail?.goal.name ?? words.goalTitle,
          onBack: () => ref.read(goalsPlaceProvider.notifier).back(),
          onMenu: detail == null ? null : () => _menu(detail.goal).ignore(),
        ),
        Expanded(
          child: GoalScroll(
            children: [
              ..._first(words),
              if (page.failed)
                GoalProblem(
                  title: words.goalFailed,
                  text: words.goalFailedHelp,
                  onAgain: () => store.read().ignore(),
                  onDismiss: store.dismiss,
                )
              else if (page.isDismissed)
                _again(words, store)
              else if (detail == null)
                const LoadingGoal()
              else ...[
                if (detail.missed.isNotEmpty && !detail.goal.isClosed)
                  MissedMonths(detail.missed),
                GoalHead(detail.goal, now: now, hidden: hidden),
                const SizedBox(height: AppCard.gap),
                GoalTable(detail, now: now, hidden: hidden),
                const SizedBox(height: AppCard.gap),
                LinkedBonds(
                  detail.bonds,
                  hidden: hidden,
                  onOpen: widget.onBond,
                  onLink: widget.onPortfolio,
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }
}

/// What was just done, with Undo after Archive goal.
class _Line extends ReadingWidget {
  const _Line();

  @override
  Widget build(BuildContext context, StateReader ref) {
    final toast = ref.watch(toastProvider);
    if (toast == null) return const SizedBox.shrink();
    final lines = ref.read(toastProvider.notifier);
    final undo = toast.undo != null;
    return ToastBox(
      toast.text,
      action: undo ? AppLocalizations.of(context).undo : null,
      onAct: lines.undo,
      onHold: lines.hold,
    );
  }
}
