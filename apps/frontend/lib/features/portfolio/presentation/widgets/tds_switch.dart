import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';

/// 10% or nothing.
class TdsSwitch extends StatelessWidget {
  const TdsSwitch({super.key, required this.isOn, required this.onChanged});

  final bool isOn;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      foregroundDecoration: BoxDecoration(
        border: Border.all(color: AppColor.accent),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      clipBehavior: Clip.antiAlias,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (final (on, text) in [
            (true, words.portfolioTdsOn),
            (false, words.portfolioTdsOff),
          ])
            Semantics(
              container: true,
              button: true,
              selected: on == isOn,
              label: words.portfolioTds,
              child: Material(
                color: on == isOn ? AppColor.accent : AppColor.surface,
                child: InkWell(
                  onTap: () => onChanged(on),
                  child: Container(
                    constraints: const BoxConstraints(
                      minWidth: 58,
                      minHeight: AppSize.touch,
                    ),
                    padding: const EdgeInsets.symmetric(horizontal: 6),
                    child: Center(
                      widthFactor: 1,
                      heightFactor: 1,
                      child: Text(
                        text,
                        style: PortfolioText.button.copyWith(
                          color: on == isOn ? AppColor.onAccent : null,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
