import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';

/// Interest, TDS and what is left of one payout; the last one also brings the
/// principal.
class InterestRows extends StatelessWidget {
  const InterestRows(
    this.interest, {
    required this.money,
    this.principalMinor = 0,
    super.key,
  });

  final Interest interest;
  final Money money;
  final int principalMinor;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final hasPrincipal = principalMinor > 0;
    return Column(
      children: [
        FactRow(words.portfolioBeforeTds, money(interest.grossMinor)),
        FactRow(
          words.portfolioTdsRow,
          words.portfolioMinus(money(interest.tdsMinor)),
          color: AppColor.error,
        ),
        if (hasPrincipal)
          FactRow(words.portfolioPrincipalRow, money(principalMinor)),
        FactRow(
          hasPrincipal ? words.portfolioYouGet : words.portfolioAfterTds,
          money(interest.netMinor + principalMinor),
          color: AppColor.success,
        ),
      ],
    );
  }
}
