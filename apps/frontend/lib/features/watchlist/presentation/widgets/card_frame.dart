import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// The outline of a company card (FE-D-38). The loading cards have the same
/// one, so that nothing jumps when the bonds come.
class CardFrame extends StatelessWidget {
  const CardFrame({required this.child, this.danger = false, super.key});

  static const double line = 2;

  /// Between two company cards.
  static const double gap = AppSpace.l;

  /// A dangerous card has a red line and a thick red edge on the left.
  final bool danger;
  final Widget child;

  @override
  Widget build(BuildContext context) => ClipRRect(
    borderRadius: BorderRadius.circular(AppRadius.card),
    child: CustomPaint(
      foregroundPainter: danger ? const _RedEdge() : null,
      child: Container(
        // The line is taken from the inner space: the card keeps its size.
        padding: const EdgeInsets.all(AppSpace.m + 1 - line),
        decoration: BoxDecoration(
          color: AppColor.surface,
          border: Border.all(
            color: danger ? AppColor.error : AppColor.cardLine,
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
