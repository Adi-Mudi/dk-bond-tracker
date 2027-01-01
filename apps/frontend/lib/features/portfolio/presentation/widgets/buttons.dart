import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';

/// The wide button of the pages: full, or with a line only.
class WideButton extends StatelessWidget {
  const WideButton(
    this.text, {
    required this.onTap,
    this.isMain = true,
    super.key,
  });

  final String text;
  final VoidCallback? onTap;
  final bool isMain;

  @override
  Widget build(BuildContext context) => SizedBox(
    width: double.infinity,
    child: FilledButton(
      style: FilledButton.styleFrom(
        backgroundColor: isMain ? AppColor.accent : AppColor.surface,
        foregroundColor: isMain ? AppColor.onAccent : AppColor.accent,
        disabledBackgroundColor: AppColor.hairline,
        disabledForegroundColor: AppColor.ink,
        side: isMain ? null : const BorderSide(color: AppColor.accent),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
        textStyle: PortfolioText.button,
      ),
      onPressed: onTap,
      child: Text(text, textAlign: TextAlign.center),
    ),
  );
}

/// A button without a line.
class LinkButton extends StatelessWidget {
  const LinkButton(
    this.text, {
    required this.onTap,
    this.isWide = true,
    super.key,
  });

  final String text;
  final VoidCallback? onTap;
  final bool isWide;

  @override
  Widget build(BuildContext context) {
    final button = TextButton(
      style: TextButton.styleFrom(
        foregroundColor: AppColor.accent,
        minimumSize: const Size.square(AppSize.touch),
        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
        textStyle: PortfolioText.link,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.all(Radius.circular(AppRadius.button)),
        ),
      ),
      onPressed: onTap,
      child: Text(text, textAlign: TextAlign.center),
    );
    return isWide ? SizedBox(width: double.infinity, child: button) : button;
  }
}

/// One of some answers, with square corners.
class AnswerChip extends StatelessWidget {
  const AnswerChip(
    this.text, {
    required this.onTap,
    this.isOn = false,
    this.spoken,
    super.key,
  });

  final String text;
  final VoidCallback onTap;
  final bool isOn;

  /// Read aloud in place of [text].
  final String? spoken;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    button: true,
    selected: isOn,
    child: Material(
      color: isOn ? AppColor.accent : AppColor.surface,
      shape: RoundedRectangleBorder(
        side: BorderSide(
          color: isOn ? AppColor.accent : AppColor.cardLine,
          width: 1.5,
        ),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: ConstrainedBox(
          constraints: const BoxConstraints(
            minWidth: AppSize.touch,
            minHeight: AppSize.touch,
          ),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12.5, vertical: 6),
            child: Center(
              widthFactor: 1,
              heightFactor: 1,
              child: Text(
                text,
                semanticsLabel: spoken,
                style: PortfolioText.chip.copyWith(
                  color: isOn ? AppColor.onAccent : AppColor.slate,
                ),
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

/// Chips in rows with the gaps of the page.
class ChipRows extends StatelessWidget {
  const ChipRows(this.children, {super.key});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) =>
      Wrap(spacing: AppSpace.s, runSpacing: AppSpace.s, children: children);
}

/// A square sign above the list.
class ToolButton extends StatelessWidget {
  const ToolButton(
    this.name,
    this.icon, {
    required this.onTap,
    this.isOn = false,
    this.count = 0,
    super.key,
  });

  final String name;
  final IconData icon;
  final VoidCallback onTap;
  final bool isOn;

  /// Stands beside the sign from 1 on.
  final int count;

  @override
  Widget build(BuildContext context) {
    final color = isOn ? AppColor.onAccent : AppColor.slate;
    return Tooltip(
      message: name,
      excludeFromSemantics: true,
      child: Semantics(
        container: true,
        button: true,
        selected: isOn,
        label: name,
        onTap: onTap,
        excludeSemantics: true,
        child: Material(
          color: isOn ? AppColor.accent : AppColor.surface,
          shape: RoundedRectangleBorder(
            side: BorderSide(color: isOn ? AppColor.accent : AppColor.cardLine),
            borderRadius: BorderRadius.circular(AppRadius.button),
          ),
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            onTap: onTap,
            child: ConstrainedBox(
              constraints: const BoxConstraints(
                minWidth: AppSize.touch,
                minHeight: AppSize.touch,
              ),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 6),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  mainAxisAlignment: MainAxisAlignment.center,
                  spacing: 5,
                  children: [
                    Icon(icon, size: AppSize.icon, color: color),
                    if (count > 0)
                      Text(
                        '$count',
                        style: PortfolioText.bodyBold.copyWith(color: color),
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
}

/// A grey box that opens something.
class OpenBox extends StatelessWidget {
  const OpenBox({
    required this.left,
    required this.right,
    required this.onTap,
    super.key,
  });

  final Widget left;
  final Widget right;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.s),
    child: Semantics(
      container: true,
      button: true,
      child: Material(
        color: AppColor.canvas,
        shape: const RoundedRectangleBorder(
          side: BorderSide(color: AppColor.hairline),
          borderRadius: BorderRadius.all(Radius.circular(AppRadius.button)),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: AppSize.touch),
            child: Padding(
              padding: const EdgeInsets.fromLTRB(11, 8, 11, 8),
              child: Row(
                spacing: AppSpace.s,
                children: [
                  Expanded(child: Ends(left, right)),
                  const Icon(
                    Icons.chevron_right,
                    size: AppSize.icon,
                    color: AppColor.slate,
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
