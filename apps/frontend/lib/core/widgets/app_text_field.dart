import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/indian_commas.dart';
import 'package:app/l10n/app_localizations.dart';

const clearSigns = [FontFeature('ss02'), FontFeature.slashedZero()];

class AppTextField extends StatelessWidget {
  const AppTextField({
    required this.controller,
    required this.focus,
    required this.spokenName,
    this.wrong = false,
    this.capitals = false,
    this.isin = false,
    this.formatters = const [],
    this.commas = false,
    this.masked = false,
    this.roomBelow = AppSize.fabBottom,
    this.fill = AppColor.canvas,
    this.hint,
    this.keyboard,
    this.action,
    this.onTap,
    this.onChanged,
    this.onSubmitted,
    this.onClear,
    this.clearName,
    this.onTapOutside,
    this.readOnly = false,
    super.key,
  });

  final TextEditingController controller;
  final FocusNode focus;
  final String spokenName;
  final bool wrong;
  final bool capitals;

  /// The text is an ISIN and has its colours.
  final bool isin;
  final List<TextInputFormatter> formatters;
  final bool commas;

  /// Dots stand in place of the text, for the eye and for a screen reader.
  final bool masked;

  /// What must stay in sight under the field while the keyboard is open.
  final double roomBelow;
  final Color fill;
  final String? hint;
  final TextInputType? keyboard;
  final TextInputAction? action;
  final VoidCallback? onTap;
  final VoidCallback? onChanged;
  final VoidCallback? onSubmitted;
  final VoidCallback? onClear;
  final String? clearName;
  final VoidCallback? onTapOutside;
  final bool readOnly;

  void _clear() {
    controller.clear();
    onClear?.call();
    focus.requestFocus();
  }

  Color get _line => wrong ? AppColor.error : AppColor.accent;

  OutlineInputBorder _border(Color color, [double width = 1]) =>
      OutlineInputBorder(
        borderSide: BorderSide(color: color, width: width),
        borderRadius: BorderRadius.circular(AppRadius.button),
      );

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Semantics(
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
          fit: StackFit.passthrough,
          children: [
            _field(
              tight: isin && MediaQuery.textScalerOf(context).scale(10) >= 15,
            ),
            if (masked)
              Positioned.fill(
                child: IgnorePointer(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
                    child: Align(
                      alignment: AlignmentDirectional.centerStart,
                      child: Text(words.amountDots, style: AppText.help),
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _field({required bool tight}) => TextField(
    controller: controller,
    cursorColor: _line,
    focusNode: focus,
    readOnly: readOnly,
    onTap: onTap,
    onTapOutside: onTapOutside == null ? null : (_) => onTapOutside!(),
    onChanged: (_) => onChanged?.call(),
    onSubmitted: (_) => onSubmitted?.call(),
    keyboardType: keyboard,
    autocorrect: false,
    enableSuggestions: false,
    textCapitalization: capitals
        ? TextCapitalization.characters
        : TextCapitalization.none,
    inputFormatters: [
      ...formatters,
      if (capitals) const CapitalLetters(),
      if (commas) const IndianCommas(),
    ],
    textInputAction: action,
    scrollPadding: const EdgeInsets.all(AppSize.fabBottom)
        .copyWith(bottom: roomBelow),
    style: AppText.help.copyWith(
      fontFeatures: capitals ? clearSigns : null,
      fontWeight: isin ? FontWeight.w700 : null,
      color: masked
          ? Colors.transparent
          : isin
          ? AppColor.isin
          : null,
      backgroundColor: isin ? AppColor.isinSoft : null,
    ),
    decoration: InputDecoration(
      filled: true,
      fillColor: fill,
      hintText: hint,
      hintStyle: AppText.help.copyWith(color: AppColor.slate),
      constraints: const BoxConstraints(minHeight: AppSize.touch),
      // Large bold letters of an ISIN need the room.
      contentPadding: EdgeInsets.symmetric(
        horizontal: tight ? 3 : 12,
        vertical: 14,
      ),
      enabledBorder: _border(_line),
      focusedBorder: _border(_line, 2),
      suffixIcon: onClear == null
          ? null
          : IconButton(
              onPressed: _clear,
              tooltip: clearName,
              icon: const Icon(Icons.close, color: AppColor.slate),
            ),
    ),
  );
}

class CapitalLetters extends TextInputFormatter {
  const CapitalLetters();

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) => newValue.copyWith(
    text: newValue.text.replaceAllMapped(
      RegExp('[a-z]'),
      (letter) => letter[0]!.toUpperCase(),
    ),
  );
}
