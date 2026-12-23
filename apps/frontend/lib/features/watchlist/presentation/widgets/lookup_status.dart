import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/l10n/app_localizations.dart';

class LookupStatus extends StatelessWidget {
  const LookupStatus({required this.view, required this.onRetry, super.key});

  final LookupView view;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return switch (view.stage) {
      LookupStage.idle ||
      LookupStage.invalid ||
      LookupStage.mistyped => const SizedBox.shrink(),
      LookupStage.checking => _StatePill(
        words.lookupChecking,
        color: AppColor.slate,
        background: AppColor.canvas,
        mark: const _CheckingMark(),
      ),
      LookupStage.found => _StatePill(
        words.lookupFound,
        color: AppColor.success,
        background: AppColor.successSoft,
      ),
      LookupStage.notFound => _StatePill(
        words.lookupNotFound,
        color: AppColor.warning,
        background: AppColor.warningSoft,
      ),
      LookupStage.waiting => Semantics(
        liveRegion: view.left == view.wait,
        child: Text(
          words.lookupWait(view.left),
          style: AppText.caption.copyWith(color: AppColor.warning),
        ),
      ),
      LookupStage.offline => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _StatePill(
            words.lookupOffline,
            color: AppColor.error,
            background: AppColor.errorSoft,
          ),
          const SizedBox(height: AppSpace.s),
          _OfflineStrip(onRetry: onRetry),
        ],
      ),
    };
  }
}

class _StatePill extends StatelessWidget {
  const _StatePill(
    this.text, {
    required this.color,
    required this.background,
    this.mark,
  });

  final String text;
  final Color color;
  final Color background;
  final Widget? mark;

  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.s,
        vertical: AppSpace.xs,
      ),
      decoration: BoxDecoration(
        color: background,
        border: Border.all(color: color.withValues(alpha: 0.3)),
        borderRadius: BorderRadius.circular(AppSpace.xs),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          mark ?? Icon(Icons.circle, size: AppSize.dot, color: color),
          const SizedBox(width: AppSpace.xs),
          Flexible(
            child: Text(
              text,
              style: AppText.navCodeStrong.copyWith(color: color),
            ),
          ),
        ],
      ),
    ),
  );
}

class _CheckingMark extends StatelessWidget {
  const _CheckingMark();

  @override
  Widget build(BuildContext context) => ExcludeSemantics(
    child: MediaQuery.disableAnimationsOf(context)
        ? const Icon(
            Icons.hourglass_empty,
            size: AppSize.iconSmall,
            color: AppColor.slate,
          )
        : const SizedBox.square(
            dimension: 12,
            child: CircularProgressIndicator(
              strokeWidth: 2,
              color: AppColor.slate,
            ),
          ),
  );
}

class _OfflineStrip extends StatelessWidget {
  const _OfflineStrip({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return ClipRRect(
      borderRadius: BorderRadius.circular(AppRadius.card),
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: const BoxDecoration(
          color: AppColor.errorSoft,
          border: Border(left: BorderSide(color: AppColor.error, width: 4)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(
                  Icons.error_outline,
                  size: AppSize.icon,
                  color: AppColor.error,
                ),
                const SizedBox(width: AppSpace.s),
                Expanded(
                  child: Text(words.lookupBanner, style: AppText.caption),
                ),
              ],
            ),
            Align(
              alignment: AlignmentDirectional.centerEnd,
              child: FilledButton(
                style: FilledButton.styleFrom(backgroundColor: AppColor.error),
                onPressed: onRetry,
                child: Text(words.retry),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
