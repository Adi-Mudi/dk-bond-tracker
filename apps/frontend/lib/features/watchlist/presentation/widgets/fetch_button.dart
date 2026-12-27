import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/l10n/app_localizations.dart';

/// Fetch, or the seconds left while the bond websites need a pause.
class FetchButton extends StatelessWidget {
  const FetchButton({required this.view, required this.onFetch, super.key});

  final LookupView view;
  final VoidCallback onFetch;

  @override
  Widget build(BuildContext context) {
    final label = Text(AppLocalizations.of(context).fetch);
    if (view.left == 0) {
      return FilledButton(
        onPressed: view.canFetch ? onFetch : null,
        child: label,
      );
    }
    return FilledButton(
      style: FilledButton.styleFrom(
        disabledBackgroundColor: AppColor.hairline,
        disabledForegroundColor: AppColor.ink,
      ),
      onPressed: null,
      child: Stack(
        alignment: Alignment.center,
        children: [
          Opacity(opacity: 0, alwaysIncludeSemantics: true, child: label),
          Positioned.fill(
            child: ExcludeSemantics(
              child: OverflowBox(
                minWidth: AppSize.ring,
                maxWidth: AppSize.ring,
                minHeight: AppSize.ring,
                maxHeight: AppSize.ring,
                child: _Ring(view),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _Ring extends StatelessWidget {
  const _Ring(this.view);

  final LookupView view;

  @override
  Widget build(BuildContext context) => Stack(
    fit: StackFit.expand,
    children: [
      if (!MediaQuery.disableAnimationsOf(context))
        CircularProgressIndicator(
          value: view.left / view.wait,
          strokeWidth: 3,
          color: AppColor.accent,
          backgroundColor: AppColor.surface,
        ),
      Padding(
        padding: const EdgeInsets.all(AppSpace.xs),
        child: FittedBox(
          fit: BoxFit.scaleDown,
          child: Text(
            '${view.left}',
            style: AppText.button.copyWith(
              fontFeatures: const [FontFeature.tabularFigures()],
            ),
          ),
        ),
      ),
    ],
  );
}
