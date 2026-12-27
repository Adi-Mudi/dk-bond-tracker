import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

/// A window over the form: the title and Close stay, the middle scrolls.
Future<void> showInfoWindow(
  BuildContext context, {
  required String title,
  required Widget child,
}) {
  FocusManager.instance.primaryFocus?.unfocus();
  return showDialog<void>(
    context: context,
    builder: (context) => AlertDialog(
      backgroundColor: AppColor.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppRadius.sheet),
      ),
      insetPadding: const EdgeInsets.all(AppSpace.m),
      title: Text(title, style: AppText.heading),
      content: SizedBox(
        width: double.maxFinite,
        child: SingleChildScrollView(child: child),
      ),
      actions: [
        FilledButton(
          style: FilledButton.styleFrom(
            minimumSize: const Size(AppSize.touch, AppSize.touch),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(AppRadius.button),
            ),
          ),
          onPressed: () => Navigator.pop(context),
          child: Text(AppLocalizations.of(context).close),
        ),
      ],
    ),
  );
}

/// A text with More beside it, or under it when both do not fit in one line.
class MoreRow extends StatelessWidget {
  const MoreRow(
    this.text, {
    required this.moreSpoken,
    required this.onMore,
    this.color = AppColor.slate,
    super.key,
  });

  final String text;
  final String moreSpoken;
  final VoidCallback? onMore;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final words = Text(text, style: AppText.caption.copyWith(color: color));
    if (onMore == null) {
      return Padding(
        padding: const EdgeInsets.only(top: AppSpace.xs),
        child: words,
      );
    }
    return Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: AppSpace.s,
      children: [
        words,
        TextButton(
          style: TextButton.styleFrom(
            foregroundColor: AppColor.accent,
            minimumSize: const Size(AppSize.touch, AppSize.touch),
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.s),
          ),
          onPressed: onMore,
          child: Text(
            AppLocalizations.of(context).more,
            semanticsLabel: moreSpoken,
            style: AppText.button.copyWith(fontWeight: FontWeight.w600),
          ),
        ),
      ],
    );
  }
}
