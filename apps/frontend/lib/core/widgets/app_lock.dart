import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/l10n/app_localizations.dart';

/// Asks the phone; true when the owner proved who they are. [tapped] is false when the app asks by itself.
typedef Unlock = Future<bool> Function(String reason, {required bool tapped});

/// Hides every page behind the lock page: at each start and each return, until
/// [mayOpen] says that the owner turned the lock off or paused it (SEC-02, FEAT-157).
class AppLock extends StatefulWidget {
  const AppLock({
    required this.unlock,
    required this.mayOpen,
    required this.child,
    this.nothingPrivate = false,
    super.key,
  });

  /// The engine has so long to tell the setting; then the lock asks.
  static const wait = Duration(seconds: 5);

  final Unlock unlock;

  /// True: the app opens without a question. An error or no answer is a no.
  final Future<bool> Function() mayOpen;
  final bool nothingPrivate;
  final Widget child;

  /// Asks the owner in Android's own window before the lock itself is changed.
  /// Here and not in the page, so that this window is not taken for leaving the app.
  static Future<bool> prove(BuildContext context, String reason) async =>
      await context.findAncestorStateOfType<_AppLockState>()?._prove(reason) ??
      false;

  @override
  State<AppLock> createState() => _AppLockState();
}

class _AppLockState extends State<AppLock> with WidgetsBindingObserver {
  bool _locked = true;
  bool _asking = false;
  bool _left = false;

  /// The last answer opened the app: while the next one is on its way only an
  /// empty page is shown, so that no lock page flashes at each return.
  bool _calm = false;
  bool _looking = false;

  /// The owner came back while Android's question was open: looked up after it.
  bool _missed = false;
  int _question = 0;
  int _look = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    WidgetsBinding.instance.addPostFrameCallback((_) => _open());
  }

  @override
  void didUpdateWidget(AppLock old) {
    super.didUpdateWidget(old);
    if (old.nothingPrivate && !widget.nothingPrivate) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _open());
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
      _asking = _missed = false;
      _question++;
      _leave();
    }
    // Android's own window for the lock page is no leaving. During a proof the pages are open, so they are covered.
    if (state == AppLifecycleState.hidden && !(_asking && _locked)) _leave();
    // Only after the app was really left: Android's own unlock window also ends with "resumed".
    if (state == AppLifecycleState.resumed && _left) {
      _left = false;
      _asking ? setState(() => _missed = true) : unawaited(_open());
    }
  }

  void _leave() {
    _left = true;
    _looking = false;
    _look++;
    setState(() => _locked = true);
  }

  @override
  Future<bool> didPopRoute() async {
    if (!_locked || widget.nothingPrivate) return false;
    await SystemNavigator.pop(); // Back on the lock page leaves the app.
    return true;
  }

  /// Opens the app when the setting allows it, else asks.
  Future<void> _open() async {
    if (_asking || !_locked || !mounted || widget.nothingPrivate) return;
    final look = ++_look, question = _question;
    _looking = true;
    var open = false;
    try {
      open = await widget.mayOpen().timeout(AppLock.wait);
    } on Object {
      open = false; // Not read, damaged or no answer: locked.
    }
    if (look != _look || !mounted) return;
    setState(() {
      _looking = false;
      _calm = open;
      if (open) _locked = false;
    });
    // Who tapped "Unlock" meanwhile was asked already, also when the answer was no.
    if (question == _question) await _ask();
  }

  Future<void> _ask({bool tapped = false}) async {
    if (_asking || !_locked || !mounted || widget.nothingPrivate) return;
    setState(() => _calm = false);
    if (await _phoneSaysYes(
          AppLocalizations.of(context).lockMessage,
          tapped: tapped,
        ) &&
        mounted) {
      setState(() => _locked = false);
    }
  }

  Future<bool> _prove(String reason) async {
    if (_asking || _locked) return false;
    final yes = await _phoneSaysYes(reason, tapped: false);
    if (!mounted || _asking) return false;
    if (yes) {
      _left = false;
      setState(() => _locked = false);
    }
    return yes;
  }

  /// One question at a time. The answer to a question of a closed page is no yes.
  Future<bool> _phoneSaysYes(String reason, {required bool tapped}) async {
    _asking = true;
    final question = ++_question;
    var yes = false;
    try {
      yes = await widget.unlock(reason, tapped: tapped);
    } on Exception {
      yes = false; // The lock page stays, "Unlock" asks again.
    }
    if (question != _question) return false;
    _asking = false;
    if (_missed && !yes) unawaited(_open());
    _missed = false;
    return yes;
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
        if (hidden)
          _calm && (_looking || _left)
              ? const ColoredBox(color: AppColor.canvas)
              : LockPage(onUnlock: () => _ask(tapped: true)),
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
