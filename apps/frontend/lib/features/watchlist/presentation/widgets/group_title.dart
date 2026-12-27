import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/l10n/app_localizations.dart';

class GroupTitle extends StatelessWidget {
  const GroupTitle(this.text, {required this.needed, super.key});

  final String text;

  /// All boxes of the group must be full; else they are optional.
  final bool needed;

  @override
  Widget build(BuildContext context) {
    final title = Semantics(
      header: true,
      child: Text(
        text,
        style: AppText.navCode.copyWith(color: AppColor.accent),
      ),
    );
    final words = AppLocalizations.of(context);
    final beside = Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.s,
        vertical: AppSpace.xxs,
      ),
      decoration: BoxDecoration(
        color: needed ? AppColor.accent : AppColor.hairline,
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
      child: Text(
        needed ? words.allNeeded : words.optional,
        style: AppText.micro.copyWith(
          color: needed ? AppColor.onAccent : AppColor.ink,
        ),
      ),
    );
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.m, bottom: AppSpace.s),
      child: largeLetters(context)
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              spacing: AppSpace.xs,
              children: [title, beside],
            )
          : Table(
              defaultVerticalAlignment: TableCellVerticalAlignment.middle,
              // A long title wraps before the tag has no room.
              columnWidths: const {
                0: MinColumnWidth(
                  IntrinsicColumnWidth(),
                  FractionColumnWidth(0.65),
                ),
                1: FlexColumnWidth(),
                2: IntrinsicColumnWidth(),
              },
              children: [
                TableRow(
                  children: [
                    title,
                    const Padding(
                      padding: EdgeInsets.symmetric(horizontal: AppSpace.s),
                      child: Divider(height: 1, color: AppColor.hairline),
                    ),
                    beside,
                  ],
                ),
              ],
            ),
    );
  }
}
