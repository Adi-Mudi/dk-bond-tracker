import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';

class GroupTitle extends StatelessWidget {
  const GroupTitle(this.text, {this.tag, super.key});

  final String text;
  final String? tag;

  @override
  Widget build(BuildContext context) {
    final title = Semantics(
      header: true,
      child: Text(
        text,
        style: AppText.navCode.copyWith(color: AppColor.accent),
      ),
    );
    final beside = [
      if (tag != null)
        Text(tag!, style: AppText.navCode.copyWith(color: AppColor.slate)),
    ];
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.m, bottom: AppSpace.s),
      child: largeLetters(context)
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [title, ...beside],
            )
          : Row(
              spacing: AppSpace.s,
              children: [
                title,
                const Expanded(
                  child: Divider(height: 1, color: AppColor.hairline),
                ),
                ...beside,
              ],
            ),
    );
  }
}
