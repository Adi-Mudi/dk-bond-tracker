import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/filter_chips.dart' show choiceMenuStyle;
import 'package:app/features/portfolio/presentation/widgets/look.dart';

/// The line around a field of the pages.
BoxDecoration fieldLook({bool isWrong = false}) => BoxDecoration(
  color: AppColor.surface,
  border: Border.all(
    color: isWrong ? AppColor.error : AppColor.accent,
    width: isWrong ? 2 : 1,
  ),
  borderRadius: BorderRadius.circular(AppRadius.button),
);

/// A field that opens something: its text and the small arrow.
class FieldButton extends StatelessWidget {
  const FieldButton(
    this.text, {
    required this.name,
    required this.onTap,
    this.isWrong = false,
    this.isShort = false,
    this.focus,
    super.key,
  });

  final String text;

  /// Read aloud before [text].
  final String name;
  final VoidCallback onTap;
  final bool isWrong;

  /// As wide as its text.
  final bool isShort;
  final FocusNode? focus;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    button: true,
    label: name,
    child: DecoratedBox(
      decoration: fieldLook(isWrong: isWrong),
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          focusNode: focus,
          onTap: onTap,
          borderRadius: BorderRadius.circular(AppRadius.button),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: AppSize.touch),
            child: Padding(
              padding: EdgeInsets.symmetric(
                horizontal: isShort ? AppSpace.s : 12,
                vertical: 6,
              ),
              child: Row(
                mainAxisSize: isShort ? MainAxisSize.min : MainAxisSize.max,
                children: [
                  Flexible(
                    fit: isShort ? FlexFit.loose : FlexFit.tight,
                    child: Text(
                      text,
                      style: isShort
                          ? PortfolioText.button
                          : PortfolioText.body,
                    ),
                  ),
                  const Icon(
                    Icons.arrow_drop_down,
                    size: AppSize.icon,
                    color: AppColor.accent,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

/// A field with a list of answers under it.
class ChoiceBox<T> extends StatelessWidget {
  const ChoiceBox({
    required this.name,
    required this.text,
    required this.choices,
    required this.onChosen,
    this.chosen,
    this.isShort = false,
    this.isWrong = false,
    this.focus,
    super.key,
  });

  final String name;

  /// What stands in the field.
  final String text;
  final List<(T, String)> choices;
  final T? chosen;
  final ValueChanged<T> onChosen;
  final bool isShort;
  final bool isWrong;
  final FocusNode? focus;

  @override
  Widget build(BuildContext context) {
    final room = MediaQuery.sizeOf(context).width - 2 * AppSpace.xl;
    return MenuAnchor(
      style: choiceMenuStyle,
      crossAxisUnconstrained: false,
      menuChildren: [
        for (final (value, text) in choices)
          MenuItemButton(
            onPressed: () => onChosen(value),
            style: MenuItemButton.styleFrom(
              minimumSize: const Size.square(AppSize.touch),
              padding: const EdgeInsets.symmetric(horizontal: 12),
              foregroundColor: AppColor.ink,
              backgroundColor: value == chosen ? AppColor.accentSoft : null,
            ),
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: room),
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 6),
                child: Text(text, style: PortfolioText.body),
              ),
            ),
          ),
      ],
      builder: (context, menu, _) => FieldButton(
        text,
        name: name,
        isShort: isShort,
        isWrong: isWrong,
        focus: focus,
        onTap: () => menu.isOpen ? menu.close() : menu.open(),
      ),
    );
  }
}
