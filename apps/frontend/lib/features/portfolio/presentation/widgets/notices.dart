import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';

/// Something did not work: what, and the two ways on.
class ErrorStrip extends StatelessWidget {
  const ErrorStrip(
    this.title,
    this.text, {
    required this.onRetry,
    required this.onDismiss,
    super.key,
  });

  final String title;
  final String text;
  final VoidCallback onRetry;
  final VoidCallback onDismiss;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return RedBox(
      title: title,
      children: [
        Text(text, style: PortfolioText.help.copyWith(color: AppColor.error)),
        const SizedBox(height: AppSpace.s),
        Wrap(
          spacing: AppSpace.s,
          children: [
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: AppColor.error,
                foregroundColor: AppColor.onAccent,
                padding: const EdgeInsets.symmetric(horizontal: 14),
                textStyle: PortfolioText.chip,
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
              onPressed: onRetry,
              child: Text(words.tryAgain),
            ),
            TextButton(
              style: TextButton.styleFrom(
                foregroundColor: AppColor.accent,
                minimumSize: const Size(90, AppSize.touch),
                textStyle: PortfolioText.help.copyWith(
                  fontWeight: FontWeight.w500,
                ),
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
              onPressed: onDismiss,
              child: Text(words.dismiss),
            ),
          ],
        ),
      ],
    );
  }
}

/// The red box at the top, read aloud when it comes.
class RedBox extends StatelessWidget {
  const RedBox({required this.title, required this.children, super.key});

  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    explicitChildNodes: true,
    child: Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 9),
      padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 9),
      decoration: BoxDecoration(
        color: AppColor.errorSoft,
        border: Border.all(color: AppColor.error, width: 2),
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            spacing: AppSpace.xs,
            children: [
              const Icon(
                Icons.warning_amber,
                size: AppSize.iconSmall,
                color: AppColor.error,
              ),
              Flexible(
                child: Semantics(
                  liveRegion: true,
                  child: Text(
                    title,
                    style: PortfolioText.helpBold.copyWith(
                      color: AppColor.error,
                    ),
                  ),
                ),
              ),
            ],
          ),
          ...children,
        ],
      ),
    ),
  );
}

/// Above the payment of a missed payout (FE-D-70): the money can have come in
/// the month before.
class CameEarlyHint extends StatelessWidget {
  const CameEarlyHint({super.key});

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      margin: const EdgeInsets.only(top: AppSpace.xs, bottom: AppSpace.s),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: AppColor.warningSoft,
        border: Border.all(color: AppColor.warning),
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
      child: Text.rich(
        TextSpan(
          children: [
            TextSpan(
              text: words.portfolioCameEarly,
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            const TextSpan(text: ' '),
            TextSpan(text: words.portfolioCameEarlyHelp),
          ],
        ),
        style: PortfolioText.help.copyWith(color: AppColor.warning),
      ),
    );
  }
}

/// The white box with a broken line where nothing can be shown.
class EmptyBox extends StatelessWidget {
  const EmptyBox({
    required this.title,
    required this.text,
    required this.buttons,
    this.icon,
    super.key,
  });

  final String title;
  final String text;
  final List<Widget> buttons;
  final IconData? icon;

  @override
  Widget build(BuildContext context) => CustomPaint(
    foregroundPainter: const BrokenLine(),
    child: Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 21.5, vertical: 31.5),
      decoration: BoxDecoration(
        color: AppColor.surface,
        borderRadius: BorderRadius.circular(AppRadius.card),
      ),
      child: Column(
        children: [
          if (icon != null)
            Container(
              width: 60,
              height: 60,
              margin: const EdgeInsets.only(bottom: 10),
              decoration: BoxDecoration(
                color: AppColor.canvas,
                border: Border.all(color: AppColor.hairline),
                shape: BoxShape.circle,
              ),
              child: Icon(icon, size: AppSize.iconAdd, color: AppColor.accent),
            ),
          Text(
            title,
            textAlign: TextAlign.center,
            style: PortfolioText.bodyBold,
          ),
          const SizedBox(height: 6),
          Text(
            text,
            textAlign: TextAlign.center,
            style: PortfolioText.body.copyWith(color: AppColor.slate),
          ),
          const SizedBox(height: AppSpace.xs),
          for (final button in buttons)
            Padding(
              padding: const EdgeInsets.only(top: AppSpace.s),
              child: button,
            ),
        ],
      ),
    ),
  );
}

/// The dashed edge of a box that is empty or not built yet.
class BrokenLine extends CustomPainter {
  const BrokenLine({this.radius = AppRadius.card});

  final double radius;

  @override
  void paint(Canvas canvas, Size size) {
    final around = Path()
      ..addRRect(
        RRect.fromRectAndRadius(
          (Offset.zero & size).deflate(0.75),
          Radius.circular(radius),
        ),
      );
    final pen = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..color = AppColor.slate;
    for (final line in around.computeMetrics()) {
      for (var at = 0.0; at < line.length; at += 7) {
        canvas.drawPath(line.extractPath(at, at + 4), pen);
      }
    }
  }

  @override
  bool shouldRepaint(BrokenLine old) => old.radius != radius;
}

class _Bar extends StatelessWidget {
  const _Bar(this.width, {this.height = 15});

  final double? width;
  final double height;

  @override
  Widget build(BuildContext context) => Container(
    width: width,
    height: height,
    decoration: BoxDecoration(
      color: AppColor.cardBand,
      borderRadius: BorderRadius.circular(height > 20 ? 12 : 6),
    ),
  );
}

/// Read aloud once in place of the grey bars.
Widget _loading(BuildContext context, List<Widget> children) => Semantics(
  container: true,
  liveRegion: true,
  label: AppLocalizations.of(context).portfolioLoading,
  child: Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: children,
  ),
);

/// The cards while they load.
class CardsLoading extends StatelessWidget {
  const CardsLoading({super.key});

  Widget _ends(double left, double right, {double a = 15, double b = 15}) =>
      Padding(
        padding: const EdgeInsets.symmetric(vertical: 9),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            _Bar(left, height: a),
            _Bar(right, height: b),
          ],
        ),
      );

  @override
  Widget build(BuildContext context) => _loading(context, [
    for (var card = 0; card < 4; card++)
      Padding(
        padding: const EdgeInsets.only(bottom: AppCard.gap),
        child: AppCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _ends(170, 72, a: 19, b: 24),
              const _Bar(120),
              const SizedBox(height: 9),
              const Divider(height: 1, color: AppColor.hairline),
              _ends(60, 60),
              _ends(90, 72),
            ],
          ),
        ),
      ),
  ]);
}

/// The matrix while it loads.
class MatrixLoading extends StatelessWidget {
  const MatrixLoading({super.key});

  Widget _row(Widget first, double high) => Container(
    padding: const EdgeInsets.symmetric(vertical: 10),
    decoration: const BoxDecoration(
      border: Border(bottom: BorderSide(color: AppColor.hairline)),
    ),
    child: Row(
      spacing: AppSpace.s,
      children: [
        Expanded(flex: 2, child: first),
        for (var month = 0; month < 2; month++)
          Expanded(child: _Bar(null, height: high)),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) => _loading(context, [
    const Padding(padding: EdgeInsets.symmetric(vertical: 9), child: _Bar(170)),
    for (var row = 0; row < 2; row++) _row(const _Bar(null, height: 26), 26),
    for (var row = 0; row < 5; row++)
      _row(
        const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          spacing: 6,
          children: [
            _Bar(null, height: 18),
            _Bar(130, height: 18),
            _Bar(88, height: 18),
          ],
        ),
        18,
      ),
  ]);
}
