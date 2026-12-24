import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

class StatePill extends StatelessWidget {
  const StatePill(
    this.text, {
    required this.color,
    required this.background,
    this.mark,
    super.key,
  });

  final String text;
  final Color color;
  final Color background;
  final Widget? mark;

  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.s,
        vertical: AppSpace.xs,
      ),
      decoration: BoxDecoration(
        color: background,
        border: Border.all(color: color.withValues(alpha: 0.3)),
        borderRadius: BorderRadius.circular(AppSpace.xs),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          mark ?? Icon(Icons.circle, size: AppSize.dot, color: color),
          const SizedBox(width: AppSpace.xs),
          Flexible(
            child: Text(
              text,
              style: AppText.navCodeStrong.copyWith(color: color),
            ),
          ),
        ],
      ),
    ),
  );
}
