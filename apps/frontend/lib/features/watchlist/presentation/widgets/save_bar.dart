import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/jump_to.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';
import 'package:app/features/watchlist/presentation/state/save_bond.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/bought_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/coming_soon.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_window.dart';
import 'package:app/l10n/app_localizations.dart';

/// The end of the form: why a Save failed, Save, and Cancel.
class SaveBar extends ReadingStatefulWidget {
  const SaveBar({
    required this.isin,
    required this.form,
    required this.typed,
    required this.onNoBond,
    required this.onSaved,
    required this.onCancel,
    this.bond,
    this.ended,
    this.needed = const {},
    this.changed = const {},
    this.isFound = true,
    super.key,
  });

  /// The ISIN in the field.
  final String isin;

  /// What Save would store now; null before a Fetch ended.
  final BondForm? Function() form;
  final TypedFields typed;
  final VoidCallback onNoBond;
  final ValueChanged<String> onSaved;
  final VoidCallback onCancel;

  /// The saved bond that is changed; null for a new one.
  final SavedBond? bond;

  /// The day a new bond ended: it cannot be saved.
  final DateTime? ended;

  /// The boxes the last Save found empty and that still are.
  final Set<NeededBox> needed;

  /// The boxes with another value than the website; they never stop a Save.
  final Set<NeededBox> changed;

  /// A website told something about the bond.
  final bool isFound;

  @override
  ReadingState<SaveBar> createState() => _SaveBarState();
}

class _SaveBarState extends ReadingState<SaveBar> {
  late final AppLifecycleListener _life;
  var _askFetch = false;

  @override
  void initState() {
    super.initState();
    _life = AppLifecycleListener(onHide: _leave);
    widget.typed.changes.addListener(_changed);
  }

  @override
  void didUpdateWidget(SaveBar old) {
    super.didUpdateWidget(old);
    if (old.isin != widget.isin) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _changed();
      });
    }
  }

  /// Another page of the bottom menu is open.
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!TickerMode.valuesOf(context).enabled) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _leave();
      });
    }
  }

  @override
  void dispose() {
    widget.typed.changes.removeListener(_changed);
    _life.dispose();
    super.dispose();
  }

  SaveController get _store => ref.read(saveProvider.notifier);

  void _leave() => _store.leave();

  void _changed() {
    final form = widget.form();
    if (_askFetch && form != null) setState(() => _askFetch = false);
    _store.edited(widget.isin, form);
  }

  BondForm? _checked() {
    final form = widget.form();
    if (form == null) {
      setState(() => _askFetch = true);
      widget.onNoBond();
      return null;
    }
    final wrong = [
      if (ref.read(ownValuesProvider).wrong) widget.typed.openBox,
      ?widget.typed.firstWrong?.focus,
    ]..sort((a, b) => a.rect.top.compareTo(b.rect.top));
    if (wrong.isNotEmpty) {
      jumpTo(wrong.first);
      return null;
    }
    FocusManager.instance.primaryFocus?.unfocus();
    return form;
  }

  Future<void> _run(Future<String?> Function(BondForm form) call) async {
    final form = _checked();
    if (form == null) return;
    // The form may be left while the engine still saves.
    final saved = widget.onSaved;
    final id = await call(form);
    if (id != null) return saved(id);
    if (mounted) _showEmptyYield();
  }

  /// The page goes to the empty Expected Yield; the box keeps its place.
  void _showEmptyYield() {
    final answer = ref.read(saveProvider).answer;
    if (answer is DetailsMissing &&
        answer.boxes.contains(NeededBox.expectedYield) &&
        widget.typed.input.expectedYield == null) {
      jumpTo(widget.typed.expectedYield.focus);
    }
  }

  Future<void> _save() => _run(switch (widget.bond) {
    final bond? => (form) => _store.change(bond, form),
    null => _store.save,
  });

  Future<void> _again() => _run(switch (widget.bond) {
    final bond? => (form) => _store.change(bond, form),
    null => _store.again,
  });

  Future<void> _ask() async {
    final confirmed = await showRiskWindow(context);
    if (!mounted) return;
    if (confirmed) {
      await _run(_store.confirm);
    } else {
      _store.goBack();
    }
  }

  @override
  Widget build(BuildContext context) {
    ref
      ..listen(saveProvider.select((view) => view.window), (_, open) {
        if (open) _ask().ignore();
      })
      ..listen(ownValuesProvider.select((edits) => edits.own), (_, _) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (mounted) _changed();
        });
      });
    final words = AppLocalizations.of(context);
    final view = ref.watch(saveProvider);
    final wait = view.wait;
    final isNew = widget.bond == null;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        if (_askFetch)
          MessageBox.rows(tone: MessageTone.caution, title: words.fetchFirst),
        if (isNew && widget.ended != null)
          MessageBox.rows(
            tone: MessageTone.danger,
            title: words.endedNote(dayWords(widget.ended!)),
          )
        else
          ?_answer(words, view.answer),
        if (widget.changed.isNotEmpty)
          MessageBox.rows(
            tone: MessageTone.caution,
            title: words.youChangedCount(widget.changed.length),
            rows: [words.changedNames(widget.changed)],
          ),
        if (wait != null && !view.window)
          MessageBox.rows(
            tone: riskTone(wait.rating),
            title: words.riskTitle(wait.rating),
          ),
        _button(words, view),
        if (isNew) SoonButton(words.alreadyBought),
        TextButton(
          style: TextButton.styleFrom(
            foregroundColor: AppColor.accent,
            minimumSize: const Size.square(AppSize.touch),
          ),
          onPressed: view.busy ? null : widget.onCancel,
          child: Text(words.cancel, style: AppText.button),
        ),
      ],
    );
  }

  Widget _button(AppLocalizations words, SaveView view) {
    final wait = view.wait;
    if (view.counting && !view.window) {
      return FilledButton(
        style: waitingStyle,
        onPressed: null,
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          spacing: AppSpace.s,
          children: [
            WaitRing(wait!, size: AppSize.ring),
            Flexible(child: Text(words.saveIn(wait.left))),
          ],
        ),
      );
    }
    final off = view.busy || (widget.bond == null && widget.ended != null);
    return FilledButton(
      style: waitingStyle,
      onPressed: off ? null : () => _save().ignore(),
      child: Text(
        widget.bond == null ? words.saveToWatchlist : words.saveChanges,
      ),
    );
  }

  Widget? _answer(AppLocalizations words, SaveOutcome? answer) {
    MessageBox refused(
      String title, [
      String? help,
      String? isin,
      String? company,
    ]) => MessageBox.rows(
      tone: MessageTone.danger,
      title: title,
      rows: [?isin, ?help],
      company: company,
    );
    return switch (answer) {
      AlreadyWatched(:final isin, :final broker) => refused(
        words.refusedSame(isin, broker ?? words.noBroker),
        words.refusedSameHelp,
      ),
      CompanyWatched(:final isin, :final company) => refused(
        words.refusedCompany,
        words.refusedCompanyHelp(company ?? isin),
        isin,
        company,
      ),
      CompanyBought(:final isin, :final company) => MessageBox(
        tone: MessageTone.danger,
        title: words.refusedBought,
        said: [words.refusedBought, ?company, ?isin].join(' '),
        child: BoughtBond(isin: isin, company: company),
      ),
      InPortfolio() => refused(words.refusedLocked),
      BondEnded(:final day) => refused(words.endedNote(dayWords(day))),
      ChangedMeanwhile() => refused(
        words.changedMeanwhile,
        words.changedMeanwhileHelp,
      ),
      SaveFailed() => ProblemStrip(
        title: words.saveFailed,
        text: words.saveFailedHelp,
        onAgain: () => _again().ignore(),
        onDismiss: _store.dismiss,
      ),
      DetailsMissing() when widget.needed.isNotEmpty => Semantics(
        liveRegion: true,
        child: refused(
          words.detailsNeeded(widget.needed.length),
          widget.isFound
              ? words.boxNames(widget.needed)
              : words.detailsNeededHelp,
        ),
      ),
      DetailsMissing() || Saved() || RiskNotConfirmed() || null => null,
    };
  }
}
