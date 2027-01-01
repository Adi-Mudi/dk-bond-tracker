import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/filter_chips.dart' show choiceMenuStyle;
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/presentation/state/move_draft.dart';
import 'package:app/features/watchlist/presentation/widgets/group_card.dart';
import 'package:app/features/watchlist/presentation/widgets/move_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/move_look.dart';
import 'package:app/l10n/app_localizations.dart';

/// INTEREST CREDIT DAY: the day that counts, and a box for the one of the bank.
class CreditDayCard extends StatelessWidget {
  const CreditDayCard(this.draft, {required this.today, super.key});

  final MoveDraft draft;
  final DateTime today;

  void _edit() {
    draft.editDay();
    WidgetsBinding.instance.addPostFrameCallback(
      (_) => draft.creditDay.focus.requestFocus(),
    );
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return GroupCard(
      words.moveDayBand,
      needed: false,
      children: draft.editsDay ? _open(words) : _closed(words),
    );
  }

  List<Widget> _open(AppLocalizations words) {
    final slip = draft.shownSlip(MoveBox.creditDay, today);
    final website = draft.bond.site.creditDay;
    return [
      MoveFrame(
        words.moveDayBox,
        error: slip == null ? null : words.boxSlip(slip, draft),
        child: AppTextField(
          controller: draft.creditDay.text,
          focus: draft.creditDay.focus,
          spokenName: words.moveDayBox,
          hint: words.moveDayHint,
          fill: AppColor.surface,
          keyboard: TextInputType.number,
          action: TextInputAction.done,
          wrong: slip != null,
        ),
      ),
      Wrap(
        alignment: WrapAlignment.spaceBetween,
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: AppSpace.s,
        children: [
          Text(
            website == null
                ? words.moveDayNotKnown
                : words.moveDayWebsite('$website'),
            style: moveHint,
          ),
          MoveLink(
            website == null ? words.moveDayLeaveEmpty : words.useIt,
            onTap: draft.useWebsiteDay,
          ),
        ],
      ),
    ];
  }

  List<Widget> _closed(AppLocalizations words) {
    final day = draft.facts.creditDay;
    // The sentence for an own day of the Watchlist waits for the Developer
    // (FE-D-59); the one of the websites would be wrong there.
    final source = day == null
        ? words.moveDayUnknown
        : day == draft.bond.site.creditDay
        ? words.moveDayFromWebsites
        : null;
    return [
      Text(words.moveDay, style: moveHint),
      const SizedBox(height: 5),
      DecoratedBox(
        decoration: BoxDecoration(
          color: AppColor.canvas,
          border: Border.all(color: AppColor.hairline),
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
        child: Padding(
          padding: const EdgeInsetsDirectional.only(start: 12),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  day != null
                      ? '$day'
                      : draft.facts.payoutCycle == 'atMaturity'
                      ? words.cycleAtMaturity
                      : '—',
                  style: AppText.body.copyWith(fontWeight: FontWeight.w700),
                ),
              ),
              IconButton(
                onPressed: _edit,
                tooltip: words.editFact(words.factCreditDay),
                constraints: const BoxConstraints.tightFor(
                  width: AppSize.touch,
                  height: AppSize.touch,
                ),
                iconSize: AppSize.icon,
                color: AppColor.accent,
                icon: const Icon(Icons.edit_outlined),
              ),
            ],
          ),
        ),
      ),
      if (source != null)
        Padding(
          padding: const EdgeInsets.only(top: 5),
          child: Text(source, style: moveHint),
        ),
    ];
  }
}

/// LINK TO GOAL: the open goals, and the way to a new one.
class GoalLinkCard extends StatelessWidget {
  const GoalLinkCard(this.draft, {required this.onGoals, super.key});

  static const _narrow = 360;

  final MoveDraft draft;
  final VoidCallback onGoals;

  String _name(AppLocalizations words, OpenGoal goal) {
    bool isSame(OpenGoal one) =>
        one.name.toLowerCase() == goal.name.toLowerCase();
    return draft.goals.where(isSame).length < 2
        ? goal.name
        : words.portfolioGoalMonths(
            goal.name,
            monthWords(goal.from),
            monthWords(goal.to),
          );
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final width = MediaQuery.sizeOf(context).width;
    final chosen = draft.goal;
    final list = MenuAnchor(
      style: choiceMenuStyle,
      crossAxisUnconstrained: false,
      menuChildren: [
        for (final goal in [null, ...draft.goals])
          MenuItemButton(
            onPressed: () => draft.choose(goal),
            style: MenuItemButton.styleFrom(
              minimumSize: const Size.square(AppSize.touch),
              padding: const EdgeInsets.symmetric(horizontal: 12),
              foregroundColor: AppColor.ink,
              backgroundColor: goal?.id == chosen?.id
                  ? AppColor.accentSoft
                  : null,
            ),
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: width - 2 * AppSpace.xl),
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 6),
                child: Text(
                  goal == null ? words.portfolioAttachGoal : _name(words, goal),
                  style: AppText.body,
                ),
              ),
            ),
          ),
      ],
      builder: (context, menu, _) => OpenField(
        chosen == null ? words.portfolioAttachGoal : _name(words, chosen),
        name: words.goalTitle,
        focus: null,
        onTap: () => menu.isOpen ? menu.close() : menu.open(),
      ),
    );
    final button = OutlinedButton(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(150, AppSize.touch),
        padding: const EdgeInsets.symmetric(horizontal: 14),
        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
        backgroundColor: AppColor.surface,
        foregroundColor: AppColor.accent,
        side: const BorderSide(color: AppColor.accent),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
      ),
      onPressed: onGoals,
      child: Text(
        words.moveUpdateGoals,
        style: AppText.button.copyWith(fontWeight: FontWeight.w600),
      ),
    );
    return GroupCard(
      words.moveGoalBand,
      needed: false,
      children: [
        if (width < _narrow || largeLetters(context)) ...[
          list,
          const SizedBox(height: 6),
          Align(alignment: AlignmentDirectional.centerStart, child: button),
        ] else
          Row(
            spacing: 6,
            children: [
              Expanded(child: list),
              button,
            ],
          ),
        if (draft.closedGoal case final name?)
          Padding(
            padding: const EdgeInsets.only(top: AppSpace.xs),
            child: Semantics(
              liveRegion: true,
              child: Text(
                words.moveGoalClosed(name),
                style: AppText.caption.copyWith(color: AppColor.error),
              ),
            ),
          ),
        Padding(
          padding: const EdgeInsets.only(top: 5),
          child: Text(words.moveGoalHelp, style: moveHint),
        ),
      ],
    );
  }
}
