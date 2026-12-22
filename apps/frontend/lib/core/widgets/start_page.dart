import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

/// App icon and name. All gaps and sizes on these two pages are those of the locked screens.
class AppSign extends StatelessWidget {
  const AppSign({
    required this.shadow,
    this.spacing = -0.22,
    this.height = 1.3,
    super.key,
  });

  final BoxShadow shadow;

  /// Letter spacing and line height of the name; the three locked screens differ a little.
  final double spacing;
  final double height;

  @override
  Widget build(BuildContext context) => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      DecoratedBox(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(AppRadius.startIcon),
          boxShadow: [shadow],
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(AppRadius.startIcon),
          child: Image.asset(
            'assets/images/app-icon.png',
            width: AppSize.startIcon,
            height: AppSize.startIcon,
            excludeFromSemantics: true,
          ),
        ),
      ),
      const SizedBox(height: 20),
      Text(
        AppLocalizations.of(context).appName,
        style: AppText.brand.copyWith(height: height, letterSpacing: spacing),
        textAlign: TextAlign.center,
      ),
    ],
  );
}

/// The turning sign of the locked start screen: two arcs with an arrow each, drawn on a 24 x 24 grid.
class SyncSign extends CustomPainter {
  const SyncSign();

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.width / 24);
    const far = Radius.circular(9.75), near = Radius.circular(9);
    final path = Path()
      ..moveTo(3, 12)
      ..arcToPoint(const Offset(12, 3), radius: near)
      ..arcToPoint(const Offset(18.74, 5.74), radius: far)
      ..lineTo(21, 8)
      ..moveTo(21, 3)
      ..relativeLineTo(0, 5)
      ..relativeLineTo(-5, 0)
      ..moveTo(21, 12)
      ..arcToPoint(const Offset(12, 21), radius: near)
      ..arcToPoint(const Offset(5.26, 18.26), radius: far)
      ..lineTo(3, 16)
      ..moveTo(8, 16)
      ..lineTo(3, 16)
      ..relativeLineTo(0, 5);
    canvas.drawPath(
      path,
      Paint()
        ..color = AppColor.accent
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
  }

  @override
  bool shouldRepaint(SyncSign old) => false;
}

/// Shown while the app starts (locked screen app-start/start.html).
class StartPage extends StatefulWidget {
  const StartPage({super.key});

  @override
  State<StartPage> createState() => _StartPageState();
}

class _StartPageState extends State<StartPage>
    with SingleTickerProviderStateMixin {
  late final _turn = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 2400),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    // The sign stands still when the phone asks for reduced motion.
    MediaQuery.disableAnimationsOf(context) ? _turn.stop() : _turn.repeat();
  }

  @override
  void dispose() {
    _turn.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          AppSign(
            spacing: -0.33,
            shadow: BoxShadow(
              color: AppColor.accent.withValues(alpha: 0.14),
              offset: const Offset(0, 8),
              blurRadius: 24,
            ),
          ),
          const SizedBox(height: AppSpace.l),
          Semantics(
            label: AppLocalizations.of(context).starting,
            liveRegion: true,
            child: Container(
              width: 40,
              height: 40,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: AppColor.surface,
                shape: BoxShape.circle,
                border: Border.all(color: AppColor.hairline),
              ),
              child: RotationTransition(
                turns: _turn,
                child: const CustomPaint(
                  size: Size.square(20),
                  painter: SyncSign(),
                ),
              ),
            ),
          ),
        ],
      ),
    ),
  );
}

/// Shown when the app cannot start (locked screen app-start/fault.html).
class FaultPage extends StatelessWidget {
  const FaultPage({required this.onRetry, super.key});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(AppSpace.l),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 300),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  AppSign(
                    shadow: BoxShadow(
                      color: AppColor.ink.withValues(alpha: 0.08),
                      offset: const Offset(0, 4),
                      blurRadius: 12,
                    ),
                  ),
                  const SizedBox(height: 14),
                  ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 280),
                    child: Text(
                      words.faultMessage,
                      style: AppText.message.copyWith(
                        color: AppColor.slate,
                        height: 1.5,
                      ),
                      textAlign: TextAlign.center,
                    ),
                  ),
                  const SizedBox(height: 28),
                  ConstrainedBox(
                    constraints: const BoxConstraints(minWidth: 180),
                    child: FilledButton(
                      onPressed: onRetry,
                      child: Text(words.tryAgain, style: AppText.messageStrong),
                    ),
                  ),
                  const SizedBox(height: AppSpace.l),
                  Text(
                    words.faultHelp,
                    style: AppText.help.copyWith(
                      color: AppColor.slate,
                      height: 1.5,
                    ),
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
