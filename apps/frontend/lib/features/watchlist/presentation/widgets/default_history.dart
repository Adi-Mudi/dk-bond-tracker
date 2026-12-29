import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/l10n/app_localizations.dart';

class DefaultHistory extends StatelessWidget {
  const DefaultHistory({super.key});

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return MergeSemantics(
      child: Semantics(
        enabled: false,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          spacing: AppSpace.xs,
          children: [
            Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: AppSpace.s,
              children: [
                FactLabel(words.defaultHistory),
                SoonChip(words.comingSoon),
              ],
            ),
            Container(
              padding: const EdgeInsets.all(AppSpace.s),
              decoration: BoxDecoration(
                color: AppColor.canvas,
                border: Border.all(color: AppColor.hairline),
                borderRadius: BorderRadius.circular(AppRadius.button),
              ),
              child: Text(
                words.defaultHistoryOff,
                style: AppText.help.copyWith(
                  color: AppColor.slate,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ),
            Text(
              words.defaultHistoryHelp,
              style: AppText.micro.copyWith(color: AppColor.slate),
            ),
          ],
        ),
      ),
    );
  }
}

class SoonChip extends StatelessWidget {
  const SoonChip(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(
      horizontal: AppSpace.s,
      vertical: AppSpace.xxs,
    ),
    decoration: BoxDecoration(
      color: AppColor.warningSoft,
      border: Border.all(color: AppColor.warning.withValues(alpha: 0.3)),
      borderRadius: BorderRadius.circular(AppSpace.xs),
    ),
    child: Text(
      text,
      style: AppText.navCodeStrong.copyWith(color: AppColor.warning),
    ),
  );
}
