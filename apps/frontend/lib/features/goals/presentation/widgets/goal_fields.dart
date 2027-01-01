import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/indian_commas.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/goals/domain/usecases/goal_draft.dart';
import 'package:app/l10n/app_localizations.dart';

OutlineInputBorder _line(Color color, double width) => OutlineInputBorder(
  borderSide: BorderSide(color: color, width: width),
  borderRadius: BorderRadius.circular(AppRadius.button),
);

InputDecoration _look({required bool wrong}) {
  final color = wrong ? AppColor.error : AppColor.accent;
  return InputDecoration(
    filled: true,
    fillColor: AppColor.surface,
    constraints: const BoxConstraints(minHeight: AppSize.touch),
    contentPadding: const EdgeInsets.symmetric(horizontal: 12),
    enabledBorder: _line(color, wrong ? 2 : 1),
    focusedBorder: _line(color, 2),
  );
}

/// The name over a box; [side] stands at the end of the line.
class FieldName extends StatelessWidget {
  const FieldName(this.text, {this.side, super.key});

  final String text;
  final String? side;

  @override
  Widget build(BuildContext context) {
    final style = AppText.caption.copyWith(color: AppColor.slate);
    return Padding(
      padding: const EdgeInsets.only(top: 9, bottom: 5),
      child: Row(
        children: [
          // The box itself says its name.
          Expanded(
            child: ExcludeSemantics(child: Text(text, style: style)),
          ),
          if (side case final side?) Text(side, style: style),
        ],
      ),
    );
  }
}

/// What is wrong, under its box.
class FieldSlip extends StatelessWidget {
  const FieldSlip(this.text, {super.key});

  final String? text;

  @override
  Widget build(BuildContext context) => switch (text) {
    null => const SizedBox.shrink(),
    final text => Padding(
      padding: const EdgeInsets.only(top: AppSpace.xs),
      child: Semantics(
        liveRegion: true,
        child: Text(
          text,
          style: AppText.caption.copyWith(color: AppColor.error),
        ),
      ),
    ),
  };
}

/// At most [most] letters. The end of a longer paste is cut, and [onCut]
/// tells it.
class LetterLimit extends TextInputFormatter {
  const LetterLimit(this.most, {required this.onCut});

  final int most;
  final VoidCallback onCut;

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) {
    if (newValue.text.runes.length <= most) return newValue;
    // The cursor stands behind what came in; that is cut, not the rest.
    final end = newValue.selection.isValid
        ? newValue.selection.extentOffset
        : newValue.text.length;
    final after = newValue.text.substring(end);
    var before = newValue.text.substring(0, end).characters;
    while (before.isNotEmpty &&
        before.string.runes.length + after.runes.length > most) {
      before = before.skipLast(1);
    }
    if (newValue.text.length - oldValue.text.length > 1) onCut();
    return TextEditingValue(
      text: '$before$after',
      selection: TextSelection.collapsed(offset: before.string.length),
    );
  }
}

/// An amount with ₹ in front of it. Dots hide it until the box is tapped.
class RupeeField extends StatelessWidget {
  const RupeeField({
    required this.controller,
    required this.focus,
    required this.spokenName,
    required this.hint,
    required this.wrong,
    required this.hidden,
    required this.onChanged,
    super.key,
  });

  final TextEditingController controller;
  final FocusNode focus;
  final String spokenName;
  final String hint;
  final bool wrong;

  /// The eye of the top bar is closed.
  final bool hidden;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([controller, focus]),
    builder: (context, _) => _box(
      AppLocalizations.of(context),
      masked: hidden && !focus.hasFocus && controller.text.isNotEmpty,
    ),
  );

  Widget _box(AppLocalizations words, {required bool masked}) => Semantics(
    label: spokenName,
    textField: masked ? true : null,
    value: masked ? words.amountHidden : null,
    onTap: masked ? focus.requestFocus : null,
    validationResult: wrong
        ? SemanticsValidationResult.invalid
        : SemanticsValidationResult.none,
    child: ExcludeSemantics(
      excluding: masked,
      child: Stack(
        alignment: AlignmentDirectional.centerStart,
        children: [
          TextField(
            controller: controller,
            focusNode: focus,
            onChanged: onChanged,
            cursorColor: wrong ? AppColor.error : AppColor.accent,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            textInputAction: TextInputAction.done,
            autocorrect: false,
            enableSuggestions: false,
            inputFormatters: const [IndianCommas()],
            scrollPadding: const EdgeInsets.all(AppSize.fabBottom),
            style: AppText.help.copyWith(
              color: masked ? Colors.transparent : null,
            ),
            decoration: _look(wrong: wrong).copyWith(
              hintText: hint,
              hintStyle: AppText.help.copyWith(color: AppColor.slate),
              prefixIconConstraints: const BoxConstraints(),
              prefixIcon: Padding(
                padding: const EdgeInsetsDirectional.only(start: 13, end: 11),
                child: ExcludeSemantics(
                  child: Text(
                    '₹',
                    style: AppText.help.copyWith(
                      color: AppColor.slate,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ),
            ),
          ),
          if (masked)
            IgnorePointer(
              child: Row(
                children: [
                  // As wide as the sign, so the dots stand where the digits do.
                  const SizedBox(width: 13),
                  Text(
                    '₹',
                    style: AppText.help.copyWith(
                      color: Colors.transparent,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(width: 11),
                  Text(words.amountDots, style: AppText.help),
                ],
              ),
            ),
        ],
      ),
    ),
  );
}

/// A month and a year; with large letters one below the other.
class MonthFields extends StatelessWidget {
  const MonthFields({
    required this.name,
    required this.month,
    required this.year,
    required this.wrong,
    required this.monthFocus,
    required this.onMonth,
    required this.onYear,
    super.key,
  });

  final String name;
  final int? month;
  final int? year;
  final bool wrong;
  final FocusNode monthFocus;
  final ValueChanged<int> onMonth;
  final ValueChanged<int> onYear;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final boxes = [
      _Choice(
        spokenName: words.goalMonthOf(name),
        hint: words.goalMonth,
        value: month,
        focus: monthFocus,
        wrong: wrong,
        choices: {
          for (var at = 1; at <= 12; at++)
            at: monthWords(DateTime(2000, at)).split(' ').first,
        },
        onChoose: onMonth,
      ),
      _Choice(
        spokenName: words.goalYearOf(name),
        hint: words.goalYear,
        value: year,
        wrong: wrong,
        choices: {
          for (var at = GoalDraft.firstYear; at <= GoalDraft.lastYear; at++)
            at: '$at',
        },
        onChoose: onYear,
      ),
    ];
    return largeLetters(context)
        ? Column(spacing: AppSpace.s, children: boxes)
        : Row(
            spacing: AppSpace.s,
            children: [for (final box in boxes) Expanded(child: box)],
          );
  }
}

class _Choice extends StatelessWidget {
  const _Choice({
    required this.spokenName,
    required this.hint,
    required this.value,
    required this.wrong,
    required this.choices,
    required this.onChoose,
    this.focus,
  });

  final String spokenName;
  final String hint;
  final int? value;
  final bool wrong;
  final FocusNode? focus;
  final Map<int, String> choices;
  final ValueChanged<int> onChoose;

  @override
  Widget build(BuildContext context) {
    final style = AppText.help.copyWith(color: AppColor.ink);
    return Semantics(
      container: true,
      label: spokenName,
      validationResult: wrong
          ? SemanticsValidationResult.invalid
          : SemanticsValidationResult.none,
      child: InputDecorator(
        decoration: _look(wrong: wrong),
        child: DropdownButtonHideUnderline(
          child: DropdownButton<int>(
            value: value,
            focusNode: focus,
            isExpanded: true,
            itemHeight: null,
            menuMaxHeight: 400,
            dropdownColor: AppColor.surface,
            borderRadius: BorderRadius.circular(AppRadius.button),
            icon: const Icon(
              Icons.expand_more,
              size: AppSize.icon,
              color: AppColor.ink,
            ),
            hint: Text(hint, style: style),
            style: style,
            items: [
              for (final MapEntry(:key, :value) in choices.entries)
                DropdownMenuItem(value: key, child: Text(value)),
            ],
            onChanged: (chosen) => onChoose(chosen!),
          ),
        ),
      ),
    );
  }
}
