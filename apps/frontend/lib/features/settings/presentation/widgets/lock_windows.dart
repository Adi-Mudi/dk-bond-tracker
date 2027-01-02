import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/window_route.dart';
import 'package:app/features/settings/presentation/widgets/lock_parts.dart';
import 'package:app/features/settings/presentation/widgets/lock_sheet.dart';
import 'package:app/l10n/app_localizations.dart';

/// The two cards of the first question.
enum LockWay { pause, off }

/// Each window gives its answer, or null for Cancel, Back and a tap beside it.
Future<LockWay?> askLockWay(BuildContext context) =>
    openLockSheet(context, const _Ways());

Future<bool?> askOff(BuildContext context) =>
    openLockSheet(context, const _Off());

class _Ways extends StatelessWidget {
  const _Ways();

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        LockSheetTitle(words.lockOffQuestion),
        const SizedBox(height: AppSpace.m),
        _WayCard(
          sign: Icons.pause_circle_outline,
          title: words.lockPause,
          help: words.lockPauseHelp,
          front: AppColor.warning,
          back: AppColor.warningSoft,
          onTap: () => closeWindow(context, LockWay.pause),
        ),
        const SizedBox(height: AppSpace.m),
        _WayCard(
          sign: Icons.lock_open_outlined,
          title: words.lockOff,
          help: words.lockOffHelp,
          front: AppColor.error,
          back: AppColor.errorSoft,
          onTap: () => closeWindow(context, LockWay.off),
        ),
        const SizedBox(height: AppSpace.s),
        LockLink(words.cancel, onTap: () => closeWindow(context)),
      ],
    );
  }
}

class _WayCard extends StatelessWidget {
  const _WayCard({
    required this.sign,
    required this.title,
    required this.help,
    required this.front,
    required this.back,
    required this.onTap,
  });

  final IconData sign;
  final String title;
  final String help;
  final Color front;
  final Color back;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Semantics(
      button: true,
      child: Material(
        color: back,
        shape: RoundedRectangleBorder(
          side: BorderSide(color: front),
          borderRadius: BorderRadius.circular(AppRadius.card),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(AppSpace.m),
            child: Row(
              spacing: AppSpace.m,
              children: [
                Icon(sign, color: front, size: AppSize.avatar),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: LockText.cardTitle.copyWith(color: front),
                      ),
                      Text(help, style: LockText.help),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}

class _Off extends StatelessWidget {
  const _Off();

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        LockSheetTitle(words.lockOffQuestion),
        for (final text in [
          words.lockOffFirst,
          words.lockOffSecond,
          words.lockOffThird,
        ])
          Text(text, style: LockText.body),
        FilledButton(
          style: FilledButton.styleFrom(backgroundColor: AppColor.error),
          onPressed: () => closeWindow(context, true),
          child: Text(words.lockOff),
        ),
        LockLink(words.lockKeep, onTap: () => closeWindow(context)),
      ],
    );
  }
}
