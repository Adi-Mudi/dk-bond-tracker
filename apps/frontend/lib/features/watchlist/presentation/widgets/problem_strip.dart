import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

/// Something did not work: what, what now, and the way on.
class ProblemStrip extends StatelessWidget {
  const ProblemStrip({
    required this.title,
    required this.text,
    required this.onAgain,
    this.onDismiss,
    this.wait = 0,
    super.key,
  });

  final String title;
  final String text;
  final VoidCallback onAgain;

  /// Seconds until Try again can be tapped.
  final int wait;
  final VoidCallback? onDismiss;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return RedCard(
      children: [
        Semantics(
          liveRegion: true,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              RedTitle(title),
              Text(text, style: AppText.caption),
            ],
          ),
        ),
        RedActions(
          wait > 0 ? words.tryAgainIn(wait) : words.tryAgain,
          onAct: wait > 0 ? null : onAgain,
          onDismiss: onDismiss,
        ),
      ],
    );
  }
}

class RedCard extends StatelessWidget {
  const RedCard({required this.children, super.key});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) => ClipRRect(
    borderRadius: BorderRadius.circular(AppRadius.card),
    child: Container(
      padding: const EdgeInsets.all(12),
      decoration: const BoxDecoration(
        color: AppColor.errorSoft,
        border: Border(left: BorderSide(color: AppColor.error, width: 5)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: AppSpace.xs,
        children: children,
      ),
    ),
  );
}

class RedTitle extends StatelessWidget {
  const RedTitle(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    mainAxisSize: MainAxisSize.min,
    spacing: AppSpace.xs,
    children: [
      const Icon(
        Icons.warning_amber_rounded,
        size: AppSize.icon,
        color: AppColor.error,
      ),
      Flexible(
        child: Text(
          text,
          style: AppText.button.copyWith(
            color: AppColor.error,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    ],
  );
}

/// One red button and Dismiss beside it.
class RedActions extends StatelessWidget {
  const RedActions(
    this.text, {
    required this.onAct,
    required this.onDismiss,
    super.key,
  });

  final String text;
  final VoidCallback? onAct;
  final VoidCallback? onDismiss;

  @override
  Widget build(BuildContext context) => Wrap(
    spacing: AppSpace.s,
    children: [
      FilledButton(
        style: FilledButton.styleFrom(
          backgroundColor: AppColor.error,
          disabledBackgroundColor: AppColor.error.withValues(alpha: 0.85),
          disabledForegroundColor: AppColor.onAccent,
        ),
        onPressed: onAct,
        child: Text(text),
      ),
      if (onDismiss != null)
        TextButton(
          style: TextButton.styleFrom(
            foregroundColor: AppColor.accent,
            minimumSize: const Size.square(AppSize.touch),
          ),
          onPressed: onDismiss,
          child: Text(
            AppLocalizations.of(context).dismiss,
            style: AppText.button.copyWith(fontWeight: FontWeight.w600),
          ),
        ),
    ],
  );
}
