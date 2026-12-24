import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';

const clearSigns = [FontFeature('ss02'), FontFeature.slashedZero()];

class AppTextField extends StatefulWidget {
  const AppTextField({
    required this.controller,
    required this.spokenName,
    this.wrong = false,
    this.capitals = false,
    this.action,
    this.onChanged,
    this.onSubmitted,
    this.onClear,
    this.clearName,
    super.key,
  });

  final TextEditingController controller;
  final String spokenName;
  final bool wrong;
  final bool capitals;
  final TextInputAction? action;
  final VoidCallback? onChanged;
  final VoidCallback? onSubmitted;
  final VoidCallback? onClear;
  final String? clearName;

  @override
  State<AppTextField> createState() => _AppTextFieldState();
}

class _AppTextFieldState extends State<AppTextField> {
  final _focus = FocusNode();

  @override
  void dispose() {
    _focus.dispose();
    super.dispose();
  }

  void _clear() {
    widget.controller.clear();
    widget.onClear?.call();
    _focus.requestFocus();
  }

  Color get _line => widget.wrong ? AppColor.error : AppColor.accent;

  OutlineInputBorder _border(Color color, [double width = 1]) =>
      OutlineInputBorder(
        borderSide: BorderSide(color: color, width: width),
        borderRadius: BorderRadius.circular(AppRadius.button),
      );

  @override
  Widget build(BuildContext context) => Semantics(
    label: widget.spokenName,
    validationResult: widget.wrong
        ? SemanticsValidationResult.invalid
        : SemanticsValidationResult.none,
    child: TextField(
      controller: widget.controller,
      cursorColor: _line,
      focusNode: _focus,
      onChanged: (_) => widget.onChanged?.call(),
      onSubmitted: (_) => widget.onSubmitted?.call(),
      autocorrect: false,
      enableSuggestions: false,
      textCapitalization: widget.capitals
          ? TextCapitalization.characters
          : TextCapitalization.none,
      inputFormatters: [if (widget.capitals) const CapitalLetters()],
      textInputAction: widget.action,
      scrollPadding: const EdgeInsets.all(AppSize.fabBottom),
      style: widget.capitals
          ? AppText.help.copyWith(fontFeatures: clearSigns)
          : AppText.help,
      decoration: InputDecoration(
        filled: true,
        fillColor: AppColor.canvas,
        constraints: const BoxConstraints(minHeight: AppSize.touch),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 12,
          vertical: 14,
        ),
        enabledBorder: _border(_line),
        focusedBorder: _border(_line, 2),
        suffixIcon: widget.onClear == null
            ? null
            : IconButton(
                onPressed: _clear,
                tooltip: widget.clearName,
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
