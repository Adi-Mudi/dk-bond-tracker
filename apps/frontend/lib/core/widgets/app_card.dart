import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// Which line a card has. The thick edge stands on the left, beside the line.
enum CardTone { plain, danger, dangerWithEdge }

/// The one outer card of every page (FE-D-39). A page never draws its own;
/// boxes inside a card keep their look.
class AppCard extends StatelessWidget {
  const AppCard({
    required this.child,
    this.tone = CardTone.plain,
    this.color = AppColor.surface,
    this.inset = const EdgeInsets.all(AppSpace.m + 1),
    super.key,
  });

  static const double line = 2;

  /// Between two cards of a page.
  static const double gap = AppSpace.l;

  final CardTone tone;
  final Color color;

  /// From the outer rim to the content; the line is a part of it.
  final EdgeInsets inset;
  final Widget child;

  @override
  Widget build(BuildContext context) => ClipRRect(
    borderRadius: BorderRadius.circular(AppRadius.card),
    child: CustomPaint(
      foregroundPainter: tone == CardTone.dangerWithEdge
          ? const _RedEdge()
          : null,
      child: Container(
        padding: inset - const EdgeInsets.all(line),
        decoration: BoxDecoration(
          color: color,
          border: Border.all(
            color: tone == CardTone.plain ? AppColor.cardLine : AppColor.error,
            width: line,
          ),
          borderRadius: BorderRadius.circular(AppRadius.card),
        ),
        child: child,
      ),
    ),
  );
}

class _RedEdge extends CustomPainter {
  const _RedEdge();

  @override
  void paint(Canvas canvas, Size size) => canvas.drawRect(
    Rect.fromLTWH(0, 0, 5, size.height),
    Paint()..color = AppColor.error,
  );

  @override
  bool shouldRepaint(_RedEdge old) => false;
}
