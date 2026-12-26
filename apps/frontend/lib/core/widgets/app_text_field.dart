import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';

const clearSigns = [FontFeature('ss02'), FontFeature.slashedZero()];

class AppTextField extends StatelessWidget {
  const AppTextField({
    required this.controller,
    required this.focus,
    required this.spokenName,
    this.wrong = false,
    this.capitals = false,
    this.fill = AppColor.canvas,
    this.hint,
    this.keyboard,
    this.action,
    this.onChanged,
    this.onSubmitted,
    this.onClear,
    this.clearName,
    super.key,
  });

  final TextEditingController controller;
  final FocusNode focus;
  final String spokenName;
  final bool wrong;
  final bool capitals;
  final Color fill;
  final String? hint;
  final TextInputType? keyboard;
  final TextInputAction? action;
  final VoidCallback? onChanged;
  final VoidCallback? onSubmitted;
  final VoidCallback? onClear;
  final String? clearName;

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
  Widget build(BuildContext context) => Semantics(
    label: spokenName,
    validationResult: wrong
        ? SemanticsValidationResult.invalid
        : SemanticsValidationResult.none,
    child: TextField(
      controller: controller,
      cursorColor: _line,
      focusNode: focus,
      onChanged: (_) => onChanged?.call(),
      onSubmitted: (_) => onSubmitted?.call(),
      keyboardType: keyboard,
      autocorrect: false,
      enableSuggestions: false,
      textCapitalization: capitals
          ? TextCapitalization.characters
          : TextCapitalization.none,
      inputFormatters: [if (capitals) const CapitalLetters()],
      textInputAction: action,
      scrollPadding: const EdgeInsets.all(AppSize.fabBottom),
      style: capitals
          ? AppText.help.copyWith(fontFeatures: clearSigns)
          : AppText.help,
      decoration: InputDecoration(
        filled: true,
        fillColor: fill,
        hintText: hint,
        hintStyle: AppText.help.copyWith(color: AppColor.slate),
        constraints: const BoxConstraints(minHeight: AppSize.touch),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 12,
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
