import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/widgets/coming_soon.dart';
import 'package:app/l10n/app_localizations.dart';

class EmptyLedger extends StatelessWidget {
  const EmptyLedger({required this.onAdd, super.key});

  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return DashedBox(
      color: AppColor.surface,
      radius: AppRadius.card,
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.m,
        vertical: AppSpace.xl,
      ),
      child: Column(
        spacing: AppSpace.s,
        children: [
          const Icon(
            Icons.star_border,
            size: AppSize.ring,
            color: AppColor.accent,
          ),
          Text(
            words.emptyTitle,
            textAlign: TextAlign.center,
            style: AppText.messageStrong,
          ),
          Text(
            words.emptyText,
            textAlign: TextAlign.center,
            style: AppText.caption.copyWith(color: AppColor.slate),
          ),
          FilledButton(onPressed: onAdd, child: Text(words.addFirstBond)),
        ],
      ),
    );
  }
}

/// Grey cards while the list loads for the first time.
class LoadingCards extends StatelessWidget {
  const LoadingCards({this.count = 3, super.key});

  final int count;

  static Widget _bar(double width, double height) => FractionallySizedBox(
    alignment: AlignmentDirectional.centerStart,
    widthFactor: width,
    child: Container(
      height: height,
      margin: const EdgeInsets.only(bottom: AppSpace.s),
      decoration: BoxDecoration(
        color: AppColor.canvas,
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Semantics(
    label: AppLocalizations.of(context).loading,
    child: Column(
      spacing: 12,
      children: [
        for (var card = 0; card < count; card++)
          Container(
            padding: const EdgeInsets.all(AppSpace.m),
            decoration: BoxDecoration(
              color: AppColor.surface,
              border: Border.all(color: AppColor.hairline),
              borderRadius: BorderRadius.circular(AppRadius.card),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [_bar(0.65, 16), _bar(0.4, 16), _bar(1, 72)],
            ),
          ),
      ],
    ),
  );
}
