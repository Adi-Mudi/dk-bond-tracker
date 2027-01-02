import 'package:flutter/material.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/jump_to.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/move_desk.dart';
import 'package:app/features/watchlist/presentation/state/move_draft.dart';
import 'package:app/features/watchlist/presentation/widgets/bought_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/edit_bond.dart'
    show FormPlace;
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:app/features/watchlist/presentation/widgets/move_choices.dart';
import 'package:app/features/watchlist/presentation/widgets/move_look.dart';
import 'package:app/features/watchlist/presentation/widgets/move_purchase.dart';
import 'package:app/features/watchlist/presentation/widgets/move_windows.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_window.dart'
    show waitingStyle;
import 'package:app/l10n/app_localizations.dart';

/// Move to Portfolio of one entry of the Watchlist (FEAT-033).
class MoveBond extends ReadingWidget {
  const MoveBond(
    this.id, {
    required this.onMoved,
    required this.onGoals,
    required this.onBack,
    super.key,
  });

  final String id;

  /// The bond is in the Portfolio.
  final VoidCallback onMoved;

  /// Goals, while the move waits ([moveDetourProvider]).
  final VoidCallback onGoals;

  /// Back to the Details.
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final loaded = ref.watch(savedBondProvider(id));
    final bond = loaded.value;
    return DefaultTextStyle.merge(
      style: const TextStyle(
        height: 1.45,
        leadingDistribution: TextLeadingDistribution.even,
      ),
      child: Column(
        children: [
          _BackBar(onBack),
          Expanded(
            child: FormPlace(
              child: loaded.hasError
                  ? ProblemStrip(
                      title: words.bondFailed,
                      text: words.loadFailedHelp,
                      onAgain: () => ref.invalidate(savedBondProvider(id)),
                    )
                  : bond == null
                  ? const LoadingCards(count: 2)
                  : _MoveForm(
                      bond,
                      onMoved: onMoved,
                      onGoals: onGoals,
                      onBack: onBack,
                    ),
            ),
          ),
        ],
      ),
    );
  }
}

class _BackBar extends StatelessWidget {
  const _BackBar(this.onBack);

  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: AppSpace.s, vertical: 6),
      decoration: const BoxDecoration(
        color: AppColor.raised,
        border: Border(bottom: BorderSide(color: AppColor.hairline)),
      ),
      child: Row(
        spacing: AppSpace.s,
        children: [
          IconButton(
            tooltip: words.back,
            onPressed: onBack,
            iconSize: AppSize.icon,
            color: AppColor.accent,
            constraints: const BoxConstraints.tightFor(
              width: AppSize.touch,
              height: AppSize.touch,
            ),
            icon: const Icon(Icons.arrow_back),
          ),
          Expanded(
            child: Semantics(
              header: true,
              child: Text(words.moveToPortfolio, style: AppText.bar),
            ),
          ),
        ],
      ),
    );
  }
}

class _MoveForm extends ReadingStatefulWidget {
  const _MoveForm(
    this.bond, {
    required this.onMoved,
    required this.onGoals,
    required this.onBack,
  });

  final SavedBond bond;
  final VoidCallback onMoved;
  final VoidCallback onGoals;
  final VoidCallback onBack;

  @override
  ReadingState<_MoveForm> createState() => _MoveFormState();
}

class _MoveFormState extends ReadingState<_MoveForm> {
  late final MoveDrafts _drafts = ref.read(moveDraftsProvider);
  late final MoveDraft _draft = _drafts.of(widget.bond);
  late final MoveDesk _desk = ref.read(moveDeskProvider);
  final _firstName = FocusNode();
  final _problem = GlobalKey();
  final _goal = GlobalKey();
  var _isSeen = false;
  var _isMoved = false;

  /// A goal can change on another tab, so the goals are read each time the
  /// form is seen again.
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final seen = TickerMode.valuesOf(context).enabled;
    if (seen && !_isSeen) Future.microtask(_comeBack).ignore();
    _isSeen = seen;
  }

  @override
  void didUpdateWidget(_MoveForm old) {
    super.didUpdateWidget(old);
    _drafts.of(widget.bond);
  }

  void _comeBack() {
    if (!mounted) return;
    ref.read(moveDetourProvider.notifier).end();
    _desk.readGoals(_draft).ignore();
  }

  @override
  void dispose() {
    if (_isMoved) _drafts.forget(widget.bond.id);
    _firstName.dispose();
    super.dispose();
  }

  Future<void> _ask() async {
    if (_draft.stage != MoveStage.ready) return;
    FocusManager.instance.primaryFocus?.unfocus();
    final step = await _desk.check(_draft);
    if (!mounted) return;
    switch (step) {
      case MoveStep.moved:
        _moved();
      case MoveStep.stay:
        _showProblem();
      case MoveStep.ask:
        // On another tab nothing opens by itself; the form waits for a new tap.
        if (!_isSeen) return;
        final moved = await askToMove(context, _draft);
        if (!mounted || moved == null) return;
        moved ? _moved() : _showProblem();
    }
  }

  void _moved() {
    _isMoved = true;
    ref
        .read(toastProvider.notifier)
        .show(AppLocalizations.of(context).moveDone);
    widget.onMoved();
  }

  /// The names of the open boxes come first, then the red strip, then the
  /// goal, the only other reason to stay.
  void _showProblem() => WidgetsBinding.instance.addPostFrameCallback((_) {
    if (!mounted) return;
    if (_draft.shownSlips(ref.read(indiaDayProvider)).isNotEmpty) {
      _reach(_firstName);
    } else if (_problem.currentContext ?? _goal.currentContext
        case final strip?) {
      Scrollable.ensureVisible(strip, alignment: 0.5).ignore();
    }
  });

  void _goals() {
    ref.read(moveDetourProvider.notifier).start(widget.bond.id);
    widget.onGoals();
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final today = ref.watch(indiaDayProvider);
    final hidden = ref.watch(
      frameProvider.select((frame) => frame.amountsHidden),
    );
    return ListenableBuilder(
      listenable: _draft,
      builder: (context, _) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: AppCard.gap,
        children: [
          _top(words, today),
          PurchaseCard(_draft, today: today, hidden: hidden),
          CreditDayCard(_draft, today: today),
          GoalLinkCard(_draft, key: _goal, onGoals: _goals),
          _end(words),
        ],
      ),
    );
  }

  Widget _top(AppLocalizations words, DateTime today) {
    final slips = _draft.shownSlips(today);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 9,
      children: [
        if (slips.isNotEmpty)
          _StillNeeded(slips, first: _firstName, onTap: _jump),
        AppCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            spacing: AppSpace.xxs,
            children: [
              BondName(_draft.facts),
              Text(_yieldAndBroker(words), style: moveHint),
            ],
          ),
        ),
      ],
    );
  }

  void _jump(MoveBox box) => box == MoveBox.boughtOn
      ? _reach(_draft.day)
      : jumpTo(_draft.focusOf(box));

  /// A button does not come into view by itself when it gets the cursor.
  void _reach(FocusNode button) {
    button.requestFocus();
    Scrollable.ensureVisible(button.context!, alignment: 0.3).ignore();
  }

  String _yieldAndBroker(AppLocalizations words) {
    final input = _draft.bond.input;
    final broker = input.broker ?? words.noBroker;
    return switch (input.expectedYield) {
      final value? => words.moveYieldAndBroker(percent(value), broker),
      null => words.moveBrokerOnly(broker),
    };
  }

  Widget _end(AppLocalizations words) {
    final failure = _draft.failure;
    final isReady = _draft.stage == MoveStage.ready;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        if (failure != null)
          ProblemStrip(
            key: _problem,
            title: words.moveFailed,
            reason: switch (failure) {
              MoveCompanyBought(:final isin, :final company) => Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                spacing: AppSpace.xxs,
                children: [
                  Text(words.refusedBought, style: AppText.caption),
                  BoughtBond(isin: isin, company: company),
                ],
              ),
              _ => null,
            },
            text: words.portfolioSaveFailedHelp,
            onAgain: () => _ask().ignore(),
            onDismiss: _draft.dismiss,
          ),
        FilledButton(
          style: waitingStyle,
          onPressed: isReady ? () => _ask().ignore() : null,
          child: Text(words.moveToPortfolio, textAlign: TextAlign.center),
        ),
        MoveLink(words.cancel, onTap: widget.onBack),
      ],
    );
  }
}

/// What is still needed or wrong, above the form; a tap goes to the box.
class _StillNeeded extends StatelessWidget {
  const _StillNeeded(this.slips, {required this.first, required this.onTap});

  final Map<MoveBox, BoxSlip> slips;
  final FocusNode first;
  final ValueChanged<MoveBox> onTap;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final empty = slips.values.where((slip) => slip == BoxSlip.needed).length;
    final wrong = slips.length - empty;
    return RedCard(
      children: [
        Semantics(
          liveRegion: true,
          child: RedTitle(
            empty == 0
                ? words.portfolioCheckMarked
                : wrong == 0
                ? words.detailsNeeded(empty)
                : words.portfolioNeededAndWrong(empty, wrong),
          ),
        ),
        Wrap(
          spacing: 14,
          children: [
            for (final (at, box) in slips.keys.indexed)
              TextButton(
                focusNode: at == 0 ? first : null,
                style: TextButton.styleFrom(
                  foregroundColor: AppColor.error,
                  minimumSize: const Size.square(AppSize.touch),
                  padding: EdgeInsets.zero,
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                onPressed: () => onTap(box),
                child: Text(
                  words.boxName(box),
                  style: AppText.help.copyWith(
                    fontWeight: FontWeight.w600,
                    decoration: TextDecoration.underline,
                  ),
                ),
              ),
          ],
        ),
      ],
    );
  }
}
