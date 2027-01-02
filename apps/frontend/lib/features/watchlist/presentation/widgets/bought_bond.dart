import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/core/widgets/isin_tag.dart';

/// The bond of the same company that is in the Portfolio (FE-D-59).
class BoughtBond extends StatelessWidget {
  const BoughtBond({required this.isin, required this.company, super.key});

  final String? isin;
  final String? company;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    spacing: AppSpace.xxs,
    children: [
      if (company case final company?)
        CompanyName(company, style: AppText.help),
      if (isin case final isin?) IsinTag(isin),
    ],
  );
}
