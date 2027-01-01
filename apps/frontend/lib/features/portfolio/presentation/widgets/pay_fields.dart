import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/indian_commas.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';

/// The name over a field, what stands at its end, and the mistake below.
class FieldFrame extends StatelessWidget {
  const FieldFrame(
    this.name, {
    required this.child,
    this.beside,
    this.error,
    super.key,
  });

  final String name;
  final Widget child;
  final Widget? beside;
  final String? error;

  @override
  Widget build(BuildContext context) {
    final label = Text(name, style: PortfolioText.hint);
    return Padding(
      padding: const EdgeInsets.only(top: 9),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (beside case final beside?) Ends(label, beside) else label,
          const SizedBox(height: 5),
          child,
          if (error case final error?)
            Padding(
              padding: const EdgeInsets.only(top: AppSpace.xs),
              child: Semantics(
                liveRegion: true,
                child: Text(
                  error,
                  style: PortfolioText.hint.copyWith(color: AppColor.error),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// A field to type in: an amount with the rupee sign, or some words.
class TypeField extends StatefulWidget {
  const TypeField.amount({
    required this.name,
    required this.text,
    required this.focus,
    required this.onChanged,
    required this.hint,
    required this.isHidden,
    this.isWrong = false,
    super.key,
  }) : isAmount = true,
       longest = null;

  const TypeField.words({
    required this.name,
    required this.text,
    required this.focus,
    required this.onChanged,
    required this.longest,
    this.hint = '',
    this.isWrong = false,
    super.key,
  }) : isAmount = false,
       isHidden = false;

  /// Read aloud.
  final String name;
  final String text;
  final FocusNode focus;
  final ValueChanged<String> onChanged;
  final String hint;
  final bool isWrong;
  final bool isAmount;
  final int? longest;

  /// The eye is closed: dots, until the cursor is in the field.
  final bool isHidden;

  @override
  State<TypeField> createState() => _TypeFieldState();
}

class _TypeFieldState extends State<TypeField> {
  late final _typed = TextEditingController(text: widget.text);

  @override
  void initState() {
    super.initState();
    widget.focus.addListener(_refresh);
  }

  @override
  void didUpdateWidget(TypeField old) {
    super.didUpdateWidget(old);
    if (widget.text != _typed.text) _typed.text = widget.text;
  }

  @override
  void dispose() {
    widget.focus.removeListener(_refresh);
    _typed.dispose();
    super.dispose();
  }

  void _refresh() => setState(() {});

  @override
  Widget build(BuildContext context) {
    final isMasked =
        widget.isHidden && !widget.focus.hasFocus && widget.text.isNotEmpty;
    final field = TextField(
      controller: _typed,
      focusNode: widget.focus,
      onChanged: widget.onChanged,
      style: PortfolioText.body.copyWith(
        color: isMasked ? Colors.transparent : AppColor.ink,
      ),
      cursorColor: AppColor.accent,
      autocorrect: false,
      enableSuggestions: false,
      keyboardType: widget.isAmount
          ? const TextInputType.numberWithOptions(decimal: true)
          : TextInputType.text,
      textCapitalization: widget.isAmount
          ? TextCapitalization.none
          : TextCapitalization.sentences,
      textInputAction: TextInputAction.done,
      inputFormatters: [
        if (widget.isAmount) const IndianCommas(),
        if (widget.longest case final longest?)
          LengthLimitingTextInputFormatter(longest),
      ],
      scrollPadding: const EdgeInsets.all(AppSize.fabBottom),
      decoration: InputDecoration(
        filled: true,
        fillColor: AppColor.surface,
        hintText: widget.hint,
        hintStyle: PortfolioText.body.copyWith(color: AppColor.slate),
        constraints: const BoxConstraints(minHeight: AppSize.touch),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 12,
          vertical: 14,
        ),
        prefixIconConstraints: const BoxConstraints(),
        prefixIcon: widget.isAmount
            ? Padding(
                padding: const EdgeInsetsDirectional.only(start: 13, end: 10),
                child: ExcludeSemantics(
                  child: Text(
                    '₹',
                    style: PortfolioText.button.copyWith(color: AppColor.slate),
                  ),
                ),
              )
            : null,
        enabledBorder: _line(1),
        focusedBorder: _line(2),
      ),
    );
    return Semantics(
      label: widget.name,
      textField: isMasked ? true : null,
      value: isMasked ? AppLocalizations.of(context).amountHidden : null,
      onTap: isMasked ? widget.focus.requestFocus : null,
      validationResult: widget.isWrong
          ? SemanticsValidationResult.invalid
          : SemanticsValidationResult.none,
      child: ExcludeSemantics(
        excluding: isMasked,
        child: Stack(
          fit: StackFit.passthrough,
          children: [
            field,
            if (isMasked)
              Positioned.fill(
                left: 36,
                child: IgnorePointer(
                  child: Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      AppLocalizations.of(context).amountDots,
                      style: PortfolioText.body,
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  OutlineInputBorder _line(double width) => OutlineInputBorder(
    borderSide: BorderSide(
      color: widget.isWrong ? AppColor.error : AppColor.accent,
      width: widget.isWrong ? 2 : width,
    ),
    borderRadius: BorderRadius.circular(AppRadius.button),
  );
}

/// A field for some words, with the count of its letters.
class LongField extends StatelessWidget {
  const LongField(
    this.name,
    this.text,
    this.focus,
    this.onChanged, {
    this.hint = '',
    this.error,
    super.key,
  });

  static const _longest = 200;

  final String name;
  final String text;
  final FocusNode focus;
  final ValueChanged<String> onChanged;
  final String hint;
  final String? error;

  @override
  Widget build(BuildContext context) => FieldFrame(
    name,
    beside: Text(
      AppLocalizations.of(context).portfolioLength(text.length, _longest),
      style: PortfolioText.hint,
    ),
    error: error,
    child: TypeField.words(
      name: name,
      text: text,
      hint: hint,
      focus: focus,
      longest: _longest,
      isWrong: error != null,
      onChanged: onChanged,
    ),
  );
}

/// A day, chosen in a calendar between the purchase and today.
class DayField extends StatelessWidget {
  const DayField({
    required this.name,
    required this.day,
    required this.first,
    required this.today,
    required this.onChosen,
    required this.focus,
    this.isWrong = false,
    super.key,
  });

  final String name;
  final DateTime? day;
  final DateTime first;
  final DateTime today;
  final ValueChanged<DateTime> onChosen;
  final FocusNode focus;
  final bool isWrong;

  Future<void> _choose(BuildContext context) async {
    final chosen = await showDatePicker(
      context: context,
      initialDate: switch (day) {
        final day? when !day.isBefore(first) && !day.isAfter(today) => day,
        _ => today,
      },
      currentDate: today,
      firstDate: first,
      lastDate: today,
    );
    if (chosen != null) {
      onChosen(DateTime.utc(chosen.year, chosen.month, chosen.day));
    }
  }

  @override
  Widget build(BuildContext context) => FieldButton(
    switch (day) {
      final day? => plainDay(day),
      null => AppLocalizations.of(context).portfolioDayHint,
    },
    name: name,
    focus: focus,
    isWrong: isWrong,
    onTap: () => _choose(context).ignore(),
  );
}
