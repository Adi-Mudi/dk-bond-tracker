import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/watchlist/presentation/state/move_desk.dart';
import 'package:app/features/watchlist/presentation/state/move_draft.dart';
import 'package:app/features/watchlist/presentation/widgets/move_look.dart';
import 'package:app/features/watchlist/presentation/widgets/move_payouts.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_window.dart'
    show waitingStyle;
import 'package:app/l10n/app_localizations.dart';

/// Asks before the move: the question, or the list of the old payouts when
/// there are any. True when the bond is in the Portfolio, false when the move
/// failed, null for "Go back".
Future<bool?> askToMove(BuildContext context, MoveDraft draft) =>
    draft.lines.isEmpty
    ? showDialog<bool>(
        context: context,
        barrierDismissible: false,
        barrierColor: _shade,
        builder: (context) => _Question(draft),
      )
    : showGeneralDialog<bool>(
        context: context,
        barrierColor: _shade,
        transitionDuration: MediaQuery.disableAnimationsOf(context)
            ? Duration.zero
            : Durations.medium1,
        pageBuilder: (context, _, _) => _LowSheet(draft),
        transitionBuilder: (context, shown, _, child) => SlideTransition(
          position: Tween(
            begin: const Offset(0, 0.06),
            end: Offset.zero,
          ).animate(shown),
          child: FadeTransition(opacity: shown, child: child),
        ),
      );

final _shade = AppColor.ink.withValues(alpha: 0.53);

/// Waits for the answer of the engine: until it is there, nothing closes the
/// window and no second tap sends anything.
class MoveAnswer extends ReadingWidget {
  const MoveAnswer(
    this.draft, {
    required this.yes,
    this.isReady = _always,
    this.isNoFirst = false,
    super.key,
  });

  final MoveDraft draft;
  final String yes;

  /// Looks at the window again before anything is sent.
  final bool Function() isReady;

  /// "Go back" gets the cursor, so a key never moves the bond by mistake.
  final bool isNoFirst;

  static bool _always() => true;

  Future<void> _go(BuildContext context, StateReader ref) async {
    // A second tap can come before the button is drawn grey.
    if (draft.stage != MoveStage.ready || !isReady()) return;
    final moved = await ref.read(moveDeskProvider).confirm(draft);
    if (context.mounted) Navigator.pop(context, moved);
  }

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final isBusy = draft.stage == MoveStage.moving;
    return PopScope(
      canPop: !isBusy,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: AppSpace.s,
        children: [
          FilledButton(
            style: waitingStyle,
            onPressed: isBusy ? null : () => _go(context, ref).ignore(),
            child: Text(
              isBusy ? words.moveBusy : yes,
              textAlign: TextAlign.center,
            ),
          ),
          MoveLink(
            words.goBack,
            isFirst: isNoFirst,
            onTap: isBusy ? null : () => Navigator.pop(context),
          ),
        ],
      ),
    );
  }
}

class _Question extends StatelessWidget {
  const _Question(this.draft);

  final MoveDraft draft;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final facts = draft.facts;
    final company = facts.company;
    final title = AppText.heading.copyWith(fontWeight: FontWeight.w700);
    return Dialog(
      backgroundColor: AppColor.surface,
      insetPadding: const EdgeInsets.all(AppSpace.m),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppRadius.sheet),
      ),
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(18),
        child: OverhangHost(
          child: ListenableBuilder(
            listenable: draft,
            builder: (context, _) => Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              spacing: AppSpace.s,
              children: [
                Semantics(
                  header: true,
                  child: sentenceWith(
                    words.moveAsk,
                    company == null
                        ? TextSpan(text: words.companyMissing)
                        : WidgetSpan(
                            alignment: PlaceholderAlignment.middle,
                            // The sentence enlarges what stands in it.
                            child: MediaQuery.withNoTextScaling(
                              child: CopyTag.company(company, facts.isin),
                            ),
                          ),
                    style: title,
                  ),
                ),
                CopyTag.isin(facts.isin),
                if (draft.goal case final goal?) LinkedGoal(goal),
                Text(words.portfolioNoChangeLater, style: AppText.body),
                MoveAnswer(draft, yes: words.moveToPortfolio, isNoFirst: true),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// The list of old payouts from below, at most 94% high.
class _LowSheet extends ReadingWidget {
  const _LowSheet(this.draft);

  final MoveDraft draft;

  @override
  Widget build(BuildContext context, StateReader ref) {
    final toast = ref.watch(toastProvider);
    return Padding(
      padding: MediaQuery.viewInsetsOf(context),
      child: SafeArea(
        bottom: false,
        child: Stack(
          children: [
            Positioned.fill(
              child: FractionallySizedBox(
                heightFactor: 0.94,
                alignment: Alignment.bottomCenter,
                child: Align(
                  alignment: Alignment.bottomCenter,
                  child: Semantics(
                    scopesRoute: true,
                    namesRoute: true,
                    explicitChildNodes: true,
                    child: Material(
                      color: AppColor.raised,
                      borderRadius: const BorderRadius.vertical(
                        top: Radius.circular(AppRadius.sheet),
                      ),
                      clipBehavior: Clip.antiAlias,
                      child: OldPayoutList(draft),
                    ),
                  ),
                ),
              ),
            ),
            if (toast != null)
              Positioned(
                left: AppSpace.m,
                right: AppSpace.m,
                top: AppSpace.xs,
                child: ToastBox(toast.text, sign: Icons.check),
              ),
          ],
        ),
      ),
    );
  }
}
