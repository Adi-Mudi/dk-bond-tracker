import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/card_band.dart';
import 'package:app/core/widgets/jump_to.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';
import 'package:app/features/goals/domain/usecases/goal_draft.dart';
import 'package:app/features/goals/presentation/state/goal_form.dart';
import 'package:app/features/goals/presentation/widgets/goal_bars.dart';
import 'package:app/features/goals/presentation/widgets/goal_fields.dart';
import 'package:app/features/goals/presentation/widgets/goal_parts.dart';
import 'package:app/l10n/app_localizations.dart';

/// New goal, or Edit goal when there is an [id]. What is typed stays until it
/// is saved or cancelled.
class GoalForm extends ReadingStatefulWidget {
  const GoalForm({
    required this.id,
    required this.hidden,
    required this.onCancel,
    this.onSaved,
    this.before = const [],
    super.key,
  });

  final String? id;
  final bool hidden;
  final VoidCallback onCancel;

  /// A new goal for a waiting move: it gets the id.
  final ValueChanged<String>? onSaved;
  final List<Widget> before;

  @override
  ReadingState<GoalForm> createState() => _GoalFormState();
}

class _GoalFormState extends ReadingState<GoalForm> {
  late final GoalFormController _forms = ref.read(goalFormProvider.notifier);
  final _scroll = ScrollController();
  final _focus = {for (final box in GoalBox.values) box: FocusNode()};
  final _firstSlip = FocusNode();
  late final TextEditingController _name;
  late final TextEditingController _amount;

  /// The end of a pasted name was cut off.
  bool _cut = false;

  GoalDraft get _draft =>
      ref.read(goalFormProvider)[widget.id]?.draft ?? const GoalDraft();

  @override
  void initState() {
    super.initState();
    _name = TextEditingController(text: _draft.name);
    _amount = TextEditingController(text: _draft.amount);
    for (final box in [GoalBox.name, GoalBox.amount]) {
      _focus[box]!.addListener(() {
        if (!_focus[box]!.hasFocus && mounted) _forms.leave(widget.id, box);
      });
    }
  }

  @override
  void dispose() {
    _scroll.dispose();
    _name.dispose();
    _amount.dispose();
    _firstSlip.dispose();
    for (final node in _focus.values) {
      node.dispose();
    }
    super.dispose();
  }

  void _type(GoalDraft draft) => _forms.type(widget.id, draft);

  void _jump(GoalBox box) {
    final node = _focus[box]!;
    Scrollable.ensureVisible(
      node.context!,
      alignment: 0.5,
      duration: MediaQuery.disableAnimationsOf(context)
          ? Duration.zero
          : Durations.short4,
    ).ignore();
    jumpTo(node);
  }

  Future<void> _save(AppLocalizations words) async {
    FocusScope.of(context).unfocus();
    if (!_forms.check(widget.id)) {
      _scroll.jumpTo(0);
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _firstSlip.requestFocus();
      });
      return;
    }
    final saved = widget.onSaved;
    final id = await _forms.save(
      widget.id,
      done: widget.id != null
          ? words.goalWasChanged
          : saved != null
          ? words.goalSavedForMove
          : words.goalWasSaved,
    );
    if (id != null && widget.id == null) saved?.call(id);
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final forms = ref.watch(goalFormProvider);
    final typed = forms[widget.id] ?? const TypedGoal(GoalDraft());
    final draft = typed.draft;
    String? slip(GoalBox box) => _slipWords(words, typed.shown(box));
    final months = draft.totalMonths;
    final target = draft.target;
    return GoalScroll(
      controller: _scroll,
      topButton: false,
      below: AppSize.touch + AppSpace.l + AppSpace.xs,
      children: [
        for (final one in widget.before) _Locked(one, when: forms.busy),
        if (typed.tried && draft.slips.isNotEmpty)
          _Missing(draft.slips, first: _firstSlip, onJump: _jump),
        _Locked(
          when: forms.busy,
          AppCard(
            band: CardBand(
              words.goalFormBand,
              tag: words.allNeeded,
              strong: true,
            ),
            inset: const EdgeInsets.fromLTRB(17, 16, 17, 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                FieldName(
                  words.goalName,
                  side: words.goalNameCount(
                    draft.name.runes.length,
                    GoalDraft.longestName,
                  ),
                ),
                AppTextField(
                  controller: _name,
                  focus: _focus[GoalBox.name]!,
                  spokenName: words.goalName,
                  hint: words.goalNameHint,
                  fill: AppColor.surface,
                  wrong: slip(GoalBox.name) != null,
                  action: TextInputAction.done,
                  formatters: [
                    LetterLimit(
                      GoalDraft.longestName,
                      onCut: () => _cut = true,
                    ),
                  ],
                  onChanged: () {
                    final cut = _cut;
                    _type(_draft.copyWith(name: _name.text));
                    // The next letter takes the message away.
                    setState(() => _shownCut = cut);
                    _cut = false;
                  },
                ),
                FieldSlip(
                  _shownCut
                      ? words.goalNameCut(GoalDraft.longestName)
                      : slip(GoalBox.name),
                ),
                FieldName(words.goalStart),
                MonthFields(
                  name: words.goalStart,
                  month: draft.startMonth,
                  year: draft.startYear,
                  wrong: slip(GoalBox.start) != null,
                  monthFocus: _focus[GoalBox.start]!,
                  onMonth: (month) => _type(_draft.copyWith(startMonth: month)),
                  onYear: (year) => _type(_draft.copyWith(startYear: year)),
                ),
                FieldSlip(slip(GoalBox.start)),
                FieldName(words.goalEnd),
                MonthFields(
                  name: words.goalEnd,
                  month: draft.endMonth,
                  year: draft.endYear,
                  wrong: slip(GoalBox.end) != null,
                  monthFocus: _focus[GoalBox.end]!,
                  onMonth: (month) => _type(_draft.copyWith(endMonth: month)),
                  onYear: (year) => _type(_draft.copyWith(endYear: year)),
                ),
                FieldSlip(slip(GoalBox.end)),
                FieldName(words.goalAmount),
                RupeeField(
                  controller: _amount,
                  focus: _focus[GoalBox.amount]!,
                  spokenName: words.goalAmount,
                  hint: words.goalAmountHint,
                  wrong: slip(GoalBox.amount) != null,
                  hidden: widget.hidden,
                  onChanged: (text) => _type(_draft.copyWith(amount: text)),
                ),
                FieldSlip(slip(GoalBox.amount)),
                _Result(
                  words.goalTotalMonths,
                  months == null
                      ? words.goalNothing
                      : words.goalTotalMonthsValue(
                          months,
                          monthsOf(words, draft.start!, draft.end!),
                        ),
                ),
                _Result(
                  words.goalTarget,
                  target == null
                      ? words.goalNothing
                      : words.goalTargetValue(
                          amountOf(words, target, hidden: widget.hidden),
                        ),
                  spoken: target == null || !widget.hidden
                      ? null
                      : words.goalTargetValue(words.amountHidden),
                ),
                const SizedBox(height: 5),
                Text(
                  words.goalAutomatic,
                  style: AppText.caption.copyWith(color: AppColor.slate),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: AppCard.gap),
        if (forms.refusal is SameGoal)
          GoalMessage(words.goalSame, children: [Text(words.goalSameHelp)]),
        if (forms.refusal is GoalNotSaved || forms.refusal is GoalIsNewer)
          GoalProblem(
            title: words.goalNotSaved,
            text: words.goalNotSavedHelp,
            onAgain: () => _save(words).ignore(),
            onDismiss: _forms.dismiss,
          ),
        GoalButton(
          forms.busy
              ? words.goalSaving
              : widget.id == null
              ? words.goalSave
              : words.goalSaveChanges,
          above: 0,
          onTap: forms.busy ? null : () => _save(words).ignore(),
        ),
        const SizedBox(height: AppSpace.s),
        GoalLink(
          words.cancel,
          onTap: forms.busy
              ? null
              : () {
                  _forms.clear(widget.id);
                  widget.onCancel();
                },
        ),
      ],
    );
  }

  bool _shownCut = false;
}

/// Takes no tap, no key and no cursor while the form is being saved: what is
/// typed then would be lost.
class _Locked extends StatelessWidget {
  const _Locked(this.child, {required this.when});

  final Widget child;
  final bool when;

  @override
  Widget build(BuildContext context) => AbsorbPointer(
    absorbing: when,
    child: ExcludeFocus(excluding: when, child: child),
  );
}

String? _slipWords(AppLocalizations words, GoalSlip? slip) => switch (slip) {
  null => null,
  GoalSlip.needed => words.needed,
  GoalSlip.endBeforeStart => words.goalEndBeforeStart,
  GoalSlip.notNumber => words.amountNotNumber,
  GoalSlip.notAboveZero => words.amountNotAboveZero,
  GoalSlip.tooManyDecimals => words.amountTooManyDecimals,
  GoalSlip.tooLarge => words.amountTooLarge,
};

/// How much is missing, with a way to each box.
class _Missing extends StatelessWidget {
  const _Missing(this.slips, {required this.first, required this.onJump});

  final Map<GoalBox, GoalSlip> slips;
  final FocusNode first;
  final ValueChanged<GoalBox> onJump;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final needed = slips.values.where((slip) => slip == GoalSlip.needed).length;
    final wrong = slips.length - needed;
    return GoalMessage(
      needed == 0
          ? words.goalCheckFields
          : wrong == 0
          ? words.detailsNeeded(needed)
          : words.goalNeededAndWrong(words.detailsNeeded(needed), wrong),
      children: [
        Wrap(
          spacing: 14,
          children: [
            for (final (at, box) in slips.keys.indexed)
              TextButton(
                focusNode: at == 0 ? first : null,
                style: TextButton.styleFrom(
                  foregroundColor: AppColor.error,
                  padding: EdgeInsets.zero,
                  minimumSize: const Size.square(AppSize.touch),
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                onPressed: () => onJump(box),
                child: Text(
                  switch (box) {
                    GoalBox.name => words.goalName,
                    GoalBox.start => words.goalStart,
                    GoalBox.end => words.goalEnd,
                    GoalBox.amount => words.goalAmountShort,
                  },
                  style: AppText.help.copyWith(
                    fontWeight: FontWeight.w600,
                    decoration: TextDecoration.underline,
                    decorationColor: AppColor.error,
                  ),
                ),
              ),
          ],
        ),
      ],
    );
  }
}

/// A value that comes by itself.
class _Result extends StatelessWidget {
  const _Result(this.name, this.value, {this.spoken});

  final String name;
  final String value;
  final String? spoken;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Container(
      margin: const EdgeInsets.only(top: AppSpace.s),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
      decoration: BoxDecoration(
        color: AppColor.canvas,
        border: Border.all(color: AppColor.hairline),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(name, style: AppText.pill.copyWith(fontWeight: FontWeight.w700)),
          Text(
            value,
            semanticsLabel: spoken,
            style: AppText.caption.copyWith(color: AppColor.slate),
          ),
        ],
      ),
    ),
  );
}
