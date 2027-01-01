import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/l10n/app_localizations.dart';

/// The correction of a payment is a later part of the app.
class CorrectLater extends StatelessWidget {
  const CorrectLater(this.words, {super.key});

  final AppLocalizations words;

  @override
  Widget build(BuildContext context) => CustomPaint(
    foregroundPainter: const BrokenLine(radius: AppRadius.button),
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 7),
      child: Ends(
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              words.portfolioCorrect,
              style: PortfolioText.helpBold.copyWith(color: AppColor.slate),
            ),
            Text(
              words.portfolioCorrectHelp,
              style: PortfolioText.help.copyWith(color: AppColor.slate),
            ),
          ],
        ),
        Text(
          words.comingSoon,
          style: PortfolioText.label.copyWith(
            color: AppColor.warning,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    ),
  );
}
