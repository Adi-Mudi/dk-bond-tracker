import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// One chip of a filter row, the same on every page (shared part FilterChips).
class FilterChoice extends StatelessWidget {
  const FilterChoice(
    this.text, {
    required this.spoken,
    required this.chosen,
    required this.onTap,
    super.key,
  });

  final String text;

  /// Read aloud in place of [text].
  final String spoken;
  final bool chosen;
  final VoidCallback onTap;

  static const _corners = BorderRadius.all(Radius.circular(18));

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    button: true,
    selected: chosen,
    label: spoken,
    onTap: onTap,
    excludeSemantics: true,
    child: GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: onTap,
      child: ConstrainedBox(
        constraints: const BoxConstraints(
          minHeight: AppSize.touch,
          minWidth: AppSize.touch,
        ),
        child: Align(
          widthFactor: 1,
          heightFactor: 1,
          child: Material(
            color: chosen ? AppColor.accent : AppColor.surface,
            shape: RoundedRectangleBorder(
              side: BorderSide(
                color: chosen ? AppColor.accent : AppColor.cardLine,
                width: 1.5,
              ),
              borderRadius: _corners,
            ),
            child: InkWell(
              onTap: onTap,
              borderRadius: _corners,
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12.5,
                  vertical: 9.5,
                ),
                child: Text(
                  text,
                  style: AppText.button.copyWith(
                    color: chosen ? AppColor.onAccent : AppColor.slate,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

/// The look of a list that opens right under its button.
const MenuStyle choiceMenuStyle = MenuStyle(
  backgroundColor: WidgetStatePropertyAll(AppColor.surface),
  surfaceTintColor: WidgetStatePropertyAll(Colors.transparent),
  padding: WidgetStatePropertyAll(EdgeInsets.zero),
  side: WidgetStatePropertyAll(BorderSide(color: AppColor.cardLine, width: 2)),
  shape: WidgetStatePropertyAll(
    RoundedRectangleBorder(
      borderRadius: BorderRadius.all(Radius.circular(AppRadius.card)),
    ),
  ),
);
