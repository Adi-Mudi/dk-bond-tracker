import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/filter_chips.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/l10n/app_localizations.dart';

extension LedgerWords on AppLocalizations {
  String groupName(BondTier? group) => switch (group) {
    null => groupAll,
    BondTier.danger => tierDanger,
    BondTier.maturing => tierMaturing,
    BondTier.watching => tierWatching,
    BondTier.matured => tierMatured,
  };

  (String, String) sortName(LedgerSort sort) => switch (sort) {
    LedgerSort.monthsLeft => (sortMonths, sortMonthsHelp),
    LedgerSort.expectedYield => (expectedYieldRow, sortYieldHelp),
    LedgerSort.company => (sortCompany, sortCompanyHelp),
  };
}

/// One chip for each group with a bond in it, All first (FE-D-42).
class GroupChips extends StatelessWidget {
  const GroupChips({
    required this.watching,
    required this.groups,
    required this.chosen,
    required this.onChoose,
    super.key,
  });

  final int watching;
  final Map<BondTier, int> groups;
  final BondTier? chosen;
  final ValueChanged<BondTier?> onChoose;

  @override
  Widget build(BuildContext context) => Wrap(
    spacing: AppSpace.s,
    children: [
      for (final (group, count) in [
        (null, watching),
        for (final tier in BondTier.values)
          if (groups[tier] case final count? when count > 0) (tier, count),
      ])
        FilterChoice(
          '${AppLocalizations.of(context).groupName(group)} $count',
          spoken: AppLocalizations.of(
            context,
          ).groupSpoken(AppLocalizations.of(context).groupName(group), count),
          chosen: group == chosen,
          onTap: () => onChoose(group),
        ),
    ],
  );
}

/// "Sorted by" with the present order; the list opens right under it.
class SortMenu extends StatelessWidget {
  const SortMenu(this.sort, {required this.onSort, super.key});

  static const double _width = 290;

  final LedgerSort sort;
  final ValueChanged<LedgerSort> onSort;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final (present, _) = words.sortName(sort);
    final width = math.min(
      _width,
      MediaQuery.sizeOf(context).width - 2 * AppSpace.m,
    );
    return Row(
      spacing: AppSpace.s,
      children: [
        Flexible(
          child: ExcludeSemantics(
            child: Text(
              words.sortedBy,
              style: AppText.button.copyWith(color: AppColor.slate),
            ),
          ),
        ),
        Flexible(
          child: MenuAnchor(
            alignmentOffset: const Offset(0, AppSpace.xxs),
            style: choiceMenuStyle,
            menuChildren: [
              for (final one in LedgerSort.values)
                _Choice(
                  words.sortName(one),
                  width: width,
                  chosen: one == sort,
                  onTap: () => onSort(one),
                ),
            ],
            builder: (context, menu, _) => PopScope(
              canPop: !menu.isOpen,
              onPopInvokedWithResult: (left, _) {
                if (!left) menu.close();
              },
              child: Semantics(
                button: true,
                expanded: menu.isOpen,
                label: '${words.sortedBy} $present',
                onTap: () => _turn(menu),
                excludeSemantics: true,
                child: TextButton(
                  style: TextButton.styleFrom(
                    foregroundColor: AppColor.accent,
                    minimumSize: const Size.square(AppSize.touch),
                    padding: const EdgeInsets.symmetric(horizontal: AppSpace.s),
                  ),
                  onPressed: () => _turn(menu),
                  child: Text(
                    '$present ${menu.isOpen ? '▴' : '▾'}',
                    style: AppText.button.copyWith(fontWeight: FontWeight.w600),
                  ),
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  static void _turn(MenuController menu) =>
      menu.isOpen ? menu.close() : menu.open();
}

class _Choice extends StatelessWidget {
  const _Choice(
    this.words, {
    required this.width,
    required this.chosen,
    required this.onTap,
  });

  final (String, String) words;
  final double width;
  final bool chosen;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final (name, help) = words;
    return Semantics(
      selected: chosen,
      child: MenuItemButton(
        style: MenuItemButton.styleFrom(
          backgroundColor: chosen ? AppColor.accentSoft : AppColor.surface,
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
          minimumSize: Size(width, AppSize.touch),
          maximumSize: Size(width, double.infinity),
          shape: const RoundedRectangleBorder(),
        ),
        onPressed: onTap,
        child: SizedBox(
          width: width - 28,
          child: Row(
            spacing: AppSpace.s,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      name,
                      style: AppText.button.copyWith(
                        color: chosen ? AppColor.accent : AppColor.ink,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    Text(
                      help,
                      style: AppText.caption.copyWith(color: AppColor.slate),
                    ),
                  ],
                ),
              ),
              if (chosen)
                const Icon(
                  Icons.check,
                  size: AppSize.icon,
                  color: AppColor.accent,
                ),
            ],
          ),
        ),
      ),
    );
  }
}
