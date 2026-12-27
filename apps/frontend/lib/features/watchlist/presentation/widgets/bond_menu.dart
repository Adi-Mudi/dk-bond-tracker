import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/core/widgets/sheet_header.dart';
import 'package:app/features/watchlist/presentation/widgets/default_history.dart';
import 'package:app/l10n/app_localizations.dart';

enum BondAction { edit, remove }

/// The menu of a saved bond; null when it was closed without a choice.
Future<BondAction?> showBondMenu(BuildContext context, String isin) =>
    showModalBottomSheet<BondAction>(
      context: context,
      useRootNavigator: true,
      isScrollControlled: true,
      backgroundColor: AppColor.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(AppRadius.sheet),
        ),
      ),
      builder: (context) {
        final words = AppLocalizations.of(context);
        return SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                SheetHeader(isin, child: IsinTag(isin)),
                ListTile(
                  minTileHeight: AppSize.touch,
                  enabled: false,
                  title: Text(
                    words.viewHistory,
                    style: AppText.button.copyWith(color: AppColor.slate),
                  ),
                  trailing: SoonChip(words.comingSoon),
                ),
                ListTile(
                  minTileHeight: AppSize.touch,
                  title: Text(words.editTarget, style: AppText.button),
                  onTap: () => Navigator.pop(context, BondAction.edit),
                ),
                ListTile(
                  minTileHeight: AppSize.touch,
                  title: Text(
                    words.removeBond,
                    style: AppText.button.copyWith(color: AppColor.error),
                  ),
                  onTap: () => Navigator.pop(context, BondAction.remove),
                ),
              ],
            ),
          ),
        );
      },
    );
