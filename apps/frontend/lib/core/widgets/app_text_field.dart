import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';

class AppTextField extends StatelessWidget {
  const AppTextField({
    required this.controller,
    required this.spokenName,
    this.error,
    this.capitals = false,
    this.action,
    this.onChanged,
    this.onSubmitted,
    super.key,
  });

  final TextEditingController controller;
  final String spokenName;
  final String? error;
  final bool capitals;
  final TextInputAction? action;
  final VoidCallback? onChanged;
  final VoidCallback? onSubmitted;

  OutlineInputBorder _border(Color color, [double width = 1]) =>
      OutlineInputBorder(
        borderSide: BorderSide(color: color, width: width),
        borderRadius: BorderRadius.circular(AppRadius.button),
      );

  @override
  Widget build(BuildContext context) => Semantics(
    label: spokenName,
    child: TextField(
      controller: controller,
      onChanged: (_) => onChanged?.call(),
      onSubmitted: (_) => onSubmitted?.call(),
      autocorrect: false,
      enableSuggestions: false,
      textCapitalization: capitals
          ? TextCapitalization.characters
          : TextCapitalization.none,
      inputFormatters: [if (capitals) const CapitalLetters()],
      textInputAction: action,
      scrollPadding: const EdgeInsets.all(AppSize.fabBottom),
      style: AppText.help,
      decoration: InputDecoration(
        filled: true,
        fillColor: AppColor.canvas,
        constraints: const BoxConstraints(minHeight: AppSize.touch),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 12,
          vertical: 14,
        ),
        enabledBorder: _border(AppColor.accent),
        focusedBorder: _border(AppColor.accent, 2),
        errorBorder: _border(AppColor.error),
        focusedErrorBorder: _border(AppColor.error, 2),
        errorText: error,
        errorStyle: AppText.caption.copyWith(color: AppColor.error),
        errorMaxLines: 6,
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
