import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/l10n/app_localizations.dart';

/// A button that comes with a later part of the app.
class SoonButton extends StatelessWidget {
  const SoonButton(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Semantics(
      button: true,
      enabled: false,
      child: DashedBox(
        color: AppColor.raised,
        radius: AppRadius.button,
        padding: const EdgeInsets.symmetric(
          horizontal: AppSpace.xs,
          vertical: 6,
        ),
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 36),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                text,
                textAlign: TextAlign.center,
                style: AppText.caption.copyWith(
                  color: AppColor.slate,
                  fontWeight: FontWeight.w600,
                ),
              ),
              Text(
                AppLocalizations.of(context).comingSoon,
                textAlign: TextAlign.center,
                style: AppText.navCodeStrong.copyWith(color: AppColor.warning),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

/// A row about something that comes with a later part of the app.
class SoonRow extends StatelessWidget {
  const SoonRow(this.title, this.text, {super.key});

  final String title;
  final String text;

  @override
  Widget build(BuildContext context) {
    final about = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: AppText.button.copyWith(
            color: AppColor.slate,
            fontWeight: FontWeight.w600,
          ),
        ),
        Text(text, style: AppText.caption.copyWith(color: AppColor.slate)),
      ],
    );
    final soon = Text(
      AppLocalizations.of(context).comingSoon,
      style: AppText.navCodeStrong.copyWith(color: AppColor.warning),
    );
    return MergeSemantics(
      child: Semantics(
        enabled: false,
        child: DashedBox(
          color: AppColor.raised,
          radius: AppRadius.button,
          padding: const EdgeInsets.symmetric(
            horizontal: 10,
            vertical: AppSpace.s,
          ),
          child: largeLetters(context)
              ? Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [about, soon],
                )
              : Row(
                  spacing: AppSpace.s,
                  children: [
                    Expanded(child: about),
                    soon,
                  ],
                ),
        ),
      ),
    );
  }
}

class DashedBox extends StatelessWidget {
  const DashedBox({
    required this.child,
    required this.color,
    required this.radius,
    required this.padding,
    super.key,
  });

  final Widget child;
  final Color color;
  final double radius;
  final EdgeInsets padding;

  @override
  Widget build(BuildContext context) => CustomPaint(
    painter: _Dashes(color, radius),
    child: Padding(
      padding: padding,
      child: SizedBox(width: double.infinity, child: child),
    ),
  );
}

class _Dashes extends CustomPainter {
  const _Dashes(this.fill, this.radius);

  static const _dash = 4.0;
  static const _step = 7.0;

  final Color fill;
  final double radius;

  @override
  void paint(Canvas canvas, Size size) {
    final shape = RRect.fromRectAndRadius(
      Offset.zero & size,
      Radius.circular(radius),
    );
    final line = Paint()
      ..style = PaintingStyle.stroke
      ..color = AppColor.slate.withValues(alpha: 0.6);
    canvas.drawRRect(shape, Paint()..color = fill);
    for (final edge in (Path()..addRRect(shape)).computeMetrics()) {
      for (var at = 0.0; at < edge.length; at += _step) {
        canvas.drawPath(edge.extractPath(at, at + _dash), line);
      }
    }
  }

  @override
  bool shouldRepaint(_Dashes old) => old.fill != fill || old.radius != radius;
}
