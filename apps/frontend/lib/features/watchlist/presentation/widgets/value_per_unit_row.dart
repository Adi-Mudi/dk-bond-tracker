import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/l10n/app_localizations.dart';

class ValuePerUnitRow extends StatelessWidget {
  const ValuePerUnitRow(this.paise, {required this.hidden, super.key});

  final int? paise;
  final bool hidden;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return MergeSemantics(
      child: Container(
        padding: const EdgeInsets.all(AppSpace.s),
        decoration: BoxDecoration(
          color: AppColor.canvas,
          border: Border.all(color: AppColor.hairline),
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
        child: Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: AppSpace.s,
          runSpacing: AppSpace.xs,
          children: [
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                for (final line in [words.valuePerUnit, words.valuePerUnitHow])
                  Text(
                    line,
                    style: AppText.micro.copyWith(color: AppColor.slate),
                  ),
              ],
            ),
            Text(
              switch (paise) {
                null => '—',
                _ when hidden => words.amountDots,
                0 => words.valueBelow(rupees(1)),
                final value => rupees(value),
              },
              semanticsLabel: paise == null
                  ? words.factMissing
                  : hidden
                  ? words.amountHidden
                  : null,
              style: AppText.button,
            ),
          ],
        ),
      ),
    );
  }
}
