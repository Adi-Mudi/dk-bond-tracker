import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/widgets/state_pill.dart';
import 'package:app/l10n/app_localizations.dart';

class LookupStatus extends StatelessWidget {
  const LookupStatus({required this.view, required this.onRetry, super.key});

  final LookupView view;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return switch (view.stage) {
      LookupStage.idle || LookupStage.invalid => const SizedBox.shrink(),
      LookupStage.checking => StatePill(
        words.lookupChecking,
        color: AppColor.slate,
        background: AppColor.canvas,
        mark: const _CheckingMark(),
      ),
      LookupStage.found => StatePill(
        words.lookupFound,
        color: AppColor.success,
        background: AppColor.successSoft,
      ),
      LookupStage.notFound => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        spacing: AppSpace.s,
        children: [
          StatePill(
            words.lookupNotFound,
            color: AppColor.warning,
            background: AppColor.warningSoft,
          ),
          Text(
            words.notFoundMessage,
            style: AppText.caption.copyWith(color: AppColor.warning),
          ),
        ],
      ),
      LookupStage.waiting => Semantics(
        liveRegion: view.left == view.wait,
        child: Text(
          words.lookupWait(view.left),
          style: AppText.caption.copyWith(color: AppColor.warning),
        ),
      ),
      LookupStage.offline => _Failed(
        words.lookupOffline,
        words.offlineMessage,
        onAgain: onRetry,
      ),
      LookupStage.noAnswer => _Failed(
        words.lookupNoAnswer,
        view.left > 0 ? words.noAnswerWait(view.left) : words.noAnswerMessage,
        spoken: view.left == view.wait || view.left == 0,
      ),
      LookupStage.appError => _Failed(
        words.lookupAppError,
        words.appErrorMessage,
        onAgain: onRetry,
      ),
    };
  }
}

class _Failed extends StatelessWidget {
  const _Failed(this.label, this.message, {this.onAgain, this.spoken = false});

  final String label;
  final String message;
  final VoidCallback? onAgain;
  final bool spoken;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      StatePill(label, color: AppColor.error, background: AppColor.errorSoft),
      const SizedBox(height: AppSpace.s),
      _FailedStrip(message, onAgain: onAgain, spoken: spoken),
    ],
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

class _FailedStrip extends StatelessWidget {
  const _FailedStrip(
    this.message, {
    required this.onAgain,
    required this.spoken,
  });

  final String message;
  final VoidCallback? onAgain;
  final bool spoken;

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
                  child: Semantics(
                    liveRegion: spoken,
                    child: Text(message, style: AppText.caption),
                  ),
                ),
              ],
            ),
            if (onAgain != null) ...[
              const SizedBox(height: AppSpace.xs),
              Align(
                alignment: AlignmentDirectional.centerEnd,
                child: FilledButton(
                  style: FilledButton.styleFrom(
                    backgroundColor: AppColor.error,
                  ),
                  onPressed: onAgain,
                  child: Text(words.tryAgain),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
