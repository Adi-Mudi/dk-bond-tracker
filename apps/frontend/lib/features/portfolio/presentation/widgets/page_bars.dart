import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';

/// Holdings and Payout Details, on top of the page.
class PortfolioTabBar extends StatelessWidget {
  const PortfolioTabBar(
    this.tab, {
    required this.count,
    required this.onTap,
    super.key,
  });

  final PortfolioTab tab;

  /// Null while nobody knows it.
  final int? count;
  final ValueChanged<PortfolioTab> onTap;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.m,
        vertical: AppSpace.xs,
      ),
      decoration: const BoxDecoration(
        color: AppColor.canvas,
        border: Border(bottom: BorderSide(color: AppColor.hairline)),
      ),
      child: Row(
        children: [
          for (final one in PortfolioTab.values)
            Expanded(
              child: Semantics(
                container: true,
                button: true,
                selected: one == tab,
                child: Material(
                  color: one == tab ? AppColor.accent : AppColor.canvas,
                  borderRadius: BorderRadius.circular(AppRadius.button),
                  clipBehavior: Clip.antiAlias,
                  child: InkWell(
                    onTap: () => onTap(one),
                    child: Container(
                      constraints: const BoxConstraints(
                        minHeight: AppSize.touch,
                      ),
                      alignment: Alignment.center,
                      child: Text(
                        switch ((one, count)) {
                          (PortfolioTab.payouts, _) =>
                            words.portfolioTabPayouts,
                          (_, final count?) => words.portfolioTabHoldingsCount(
                            count,
                          ),
                          _ => words.portfolioTabHoldings,
                        },
                        textAlign: TextAlign.center,
                        style: PortfolioText.chip.copyWith(
                          color: one == tab
                              ? AppColor.onAccent
                              : AppColor.slate,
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

/// The bar on top of the page of one bond.
class PortfolioBackBar extends StatelessWidget {
  const PortfolioBackBar(this.title, {required this.onBack, super.key});

  final String title;
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) => Container(
    constraints: const BoxConstraints(minHeight: 60),
    padding: const EdgeInsets.symmetric(horizontal: AppSpace.s, vertical: 6),
    decoration: const BoxDecoration(
      color: AppColor.raised,
      border: Border(bottom: BorderSide(color: AppColor.hairline)),
    ),
    child: Row(
      spacing: AppSpace.s,
      children: [
        IconButton(
          tooltip: AppLocalizations.of(context).back,
          onPressed: onBack,
          constraints: const BoxConstraints.tightFor(
            width: AppSize.touch,
            height: AppSize.touch,
          ),
          icon: const Icon(
            Icons.arrow_back,
            size: AppSize.icon,
            color: AppColor.accent,
          ),
        ),
        Expanded(
          child: Semantics(
            header: true,
            child: Text(title, style: PortfolioText.bar),
          ),
        ),
      ],
    ),
  );
}
