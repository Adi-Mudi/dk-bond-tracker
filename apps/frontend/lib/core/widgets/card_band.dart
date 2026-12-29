import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/large_letters.dart';

/// The grey title over the full width of an [AppCard] (FE-D-40).
class CardBand extends StatelessWidget {
  const CardBand(this.title, {this.tag, this.strong = false, super.key});

  final String title;

  /// The short word at the end; null for the title alone.
  final String? tag;

  /// A dark tag; else a white one with a line.
  final bool strong;

  @override
  Widget build(BuildContext context) {
    final name = Semantics(
      header: true,
      child: Text(
        title,
        style: AppText.navCode.copyWith(color: AppColor.accent),
      ),
    );
    final word = tag;
    final beside = word == null
        ? null
        : Container(
            padding: EdgeInsets.symmetric(
              horizontal: strong ? AppSpace.s : AppSpace.s - 1,
              vertical: strong ? AppSpace.xxs : AppSpace.xxs - 1,
            ),
            decoration: BoxDecoration(
              color: strong ? AppColor.accent : AppColor.surface,
              border: strong ? null : Border.all(color: AppColor.cardLine),
              borderRadius: BorderRadius.circular(AppSpace.s),
            ),
            child: Text(
              word,
              style: AppText.micro.copyWith(
                color: strong ? AppColor.onAccent : AppColor.slate,
              ),
            ),
          );
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.m + 1 - AppCard.line,
        vertical: 11,
      ),
      decoration: const BoxDecoration(
        color: AppColor.cardBand,
        border: Border(bottom: BorderSide(color: AppColor.cardLine)),
      ),
      child: beside == null
          ? name
          : largeLetters(context)
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              spacing: AppSpace.xs,
              children: [name, beside],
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
                    name,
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
