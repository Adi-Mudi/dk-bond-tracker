import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

/// A button of a later part of the app, with COMING SOON beside it. A tap does
/// nothing.
class LaterButton extends StatelessWidget {
  const LaterButton(
    this.text, {
    this.alignment = WrapAlignment.start,
    super.key,
  });

  final String text;

  /// Where both stand when large letters set them below each other.
  final WrapAlignment alignment;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    button: true,
    enabled: false,
    label: '$text, ${AppLocalizations.of(context).comingSoon}',
    excludeSemantics: true,
    child: Wrap(
      alignment: alignment,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: 10,
      runSpacing: AppSpace.xxs,
      children: [
        OutlinedButton(
          style: OutlinedButton.styleFrom(
            minimumSize: const Size.square(AppSize.touch),
            disabledBackgroundColor: AppColor.surface,
            disabledForegroundColor: AppColor.slate,
            side: const BorderSide(color: AppColor.cardLine, width: 1.5),
            textStyle: AppText.message.copyWith(fontWeight: FontWeight.w700),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(AppRadius.button),
            ),
          ),
          onPressed: null,
          child: Text(text),
        ),
        Text(
          AppLocalizations.of(context).comingSoon,
          style: AppText.caption.copyWith(
            color: AppColor.slate,
            fontWeight: FontWeight.w700,
            letterSpacing: 0.48,
          ),
        ),
      ],
    ),
  );
}
