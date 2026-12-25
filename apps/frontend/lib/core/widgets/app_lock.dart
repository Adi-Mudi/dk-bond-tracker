import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/l10n/app_localizations.dart';

/// Asks the phone; true when the owner proved who they are. [tapped] is false when the app asks by itself.
typedef Unlock = Future<bool> Function(String reason, {required bool tapped});

/// Hides every page behind the lock page: at the start and after the app was left for [timeout] (SEC-02).
class AppLock extends StatefulWidget {
  const AppLock({
    required this.unlock,
    required this.child,
    this.timeout = Duration.zero,
    this.now = DateTime.now,
    this.nothingPrivate = false,
    super.key,
  });

  final Unlock unlock;

  /// Zero locks at once. The saved setting comes with the Settings feature.
  final Duration timeout;
  final DateTime Function() now;
  final bool nothingPrivate;
  final Widget child;

  @override
  State<AppLock> createState() => _AppLockState();
}

class _AppLockState extends State<AppLock> with WidgetsBindingObserver {
  bool _locked = true;
  bool _asking = false;
  int _question = 0;
  DateTime? _left;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    WidgetsBinding.instance.addPostFrameCallback((_) => _ask());
  }

  @override
  void didUpdateWidget(AppLock old) {
    super.didUpdateWidget(old);
    if (old.nothingPrivate && !widget.nothingPrivate) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _ask());
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.detached) {
      _asking = false;
      _question++;
      _left ??= widget.now();
      setState(() => _locked = true);
    }
    if (state == AppLifecycleState.hidden && !_asking) {
      _left ??= widget.now();
      if (widget.timeout == Duration.zero) setState(() => _locked = true);
    }
    // Only after the app was really left: Android's own unlock window also ends with "resumed".
    if (state == AppLifecycleState.resumed && _left != null) {
      final away = widget.now().difference(_left!);
      _left = null;
      // A clock that was set back must not keep the app open.
      if (away >= widget.timeout || away.isNegative) {
        setState(() => _locked = true);
      }
      if (_locked) unawaited(_ask());
    }
  }

  @override
  Future<bool> didPopRoute() async {
    if (!_locked || widget.nothingPrivate) return false;
    await SystemNavigator.pop(); // Back on the lock page leaves the app.
    return true;
  }

  Future<void> _ask({bool tapped = false}) async {
    if (_asking || !_locked || !mounted || widget.nothingPrivate) return;
    _asking = true;
    final question = ++_question;
    var open = false;
    try {
      open = await widget.unlock(
        AppLocalizations.of(context).lockMessage,
        tapped: tapped,
      );
    } on Exception {
      open = false; // The lock page stays, "Unlock" asks again.
    }
    if (question != _question) return;
    _asking = false;
    if (open && mounted) setState(() => _locked = false);
  }

  @override
  Widget build(BuildContext context) {
    final hidden = _locked && !widget.nothingPrivate;
    return Stack(
      fit: StackFit.expand,
      children: [
        // The pages keep their place, but nobody can see, touch or hear them.
        Offstage(
          offstage: hidden,
          child: ExcludeFocus(
            excluding: hidden,
            child: TickerMode(enabled: !hidden, child: widget.child),
          ),
        ),
        if (hidden) LockPage(onUnlock: () => _ask(tapped: true)),
      ],
    );
  }
}

/// Behind Android's unlock window (locked screen app-start/locked.html); nothing private is visible.
class LockPage extends StatelessWidget {
  const LockPage({required this.onUnlock, super.key});

  final VoidCallback onUnlock;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.l),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                AppSign(
                  height: 28 / 22,
                  shadow: BoxShadow(
                    color: AppColor.ink.withValues(alpha: 0.05),
                    offset: const Offset(0, 1),
                    blurRadius: 2,
                  ),
                ),
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: AppSpace.xs,
                  ),
                  decoration: const ShapeDecoration(
                    color: AppColor.surface,
                    shape: StadiumBorder(
                      side: BorderSide(color: AppColor.hairline),
                    ),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(
                        Icons.lock_outline,
                        size: AppSize.iconSmall,
                        color: AppColor.slate,
                      ),
                      const SizedBox(width: 6),
                      Flexible(
                        child: Text(
                          words.appLocked,
                          style: AppText.pill.copyWith(
                            color: AppColor.slate,
                            height: 18 / 13,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  words.lockMessage,
                  style: AppText.body.copyWith(
                    color: AppColor.slate,
                    height: 20 / 14,
                  ),
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 28),
                ConstrainedBox(
                  constraints: const BoxConstraints(minWidth: 180),
                  child: FilledButton(
                    onPressed: onUnlock,
                    child: Text(
                      words.unlock,
                      style: AppText.messageStrong.copyWith(height: 20 / 15),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
