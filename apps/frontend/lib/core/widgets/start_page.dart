import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

/// App icon and name, with a mark on the icon when something is wrong.
class AppSign extends StatelessWidget {
  const AppSign({this.fault = false, super.key});

  final bool fault;

  @override
  Widget build(BuildContext context) => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      Stack(
        clipBehavior: Clip.none,
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(AppRadius.startIcon),
            child: Image.asset(
              'assets/images/app-icon.png',
              width: AppSize.startIcon,
              height: AppSize.startIcon,
              excludeFromSemantics: true,
            ),
          ),
          if (fault)
            Positioned(
              top: -AppSpace.s,
              right: -AppSpace.s,
              child: Container(
                padding: const EdgeInsets.all(AppSpace.xs),
                decoration: BoxDecoration(
                  color: AppColor.errorSoft,
                  shape: BoxShape.circle,
                  border: Border.all(color: AppColor.canvas, width: 2),
                ),
                child: const Icon(
                  Icons.priority_high,
                  size: 16,
                  color: AppColor.error,
                ),
              ),
            ),
        ],
      ),
      const SizedBox(height: AppSpace.l),
      Text(
        AppLocalizations.of(context).appName,
        style: AppText.brand,
        textAlign: TextAlign.center,
      ),
    ],
  );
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
          const AppSign(),
          const SizedBox(height: AppSpace.l),
          Semantics(
            label: AppLocalizations.of(context).starting,
            liveRegion: true,
            child: Container(
              padding: const EdgeInsets.all(AppSpace.s),
              decoration: BoxDecoration(
                color: AppColor.surface,
                shape: BoxShape.circle,
                border: Border.all(color: AppColor.hairline),
              ),
              child: RotationTransition(
                turns: _turn,
                child: const Icon(Icons.sync, size: 22, color: AppColor.accent),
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
                  const AppSign(fault: true),
                  const SizedBox(height: AppSpace.m),
                  Text(
                    words.faultMessage,
                    style: AppText.message.copyWith(color: AppColor.slate),
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: AppSpace.l),
                  ConstrainedBox(
                    constraints: const BoxConstraints(minWidth: 180),
                    child: FilledButton(
                      onPressed: onRetry,
                      child: Text(words.tryAgain),
                    ),
                  ),
                  const SizedBox(height: AppSpace.l),
                  Text(
                    words.faultHelp,
                    style: AppText.help.copyWith(color: AppColor.slate),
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
