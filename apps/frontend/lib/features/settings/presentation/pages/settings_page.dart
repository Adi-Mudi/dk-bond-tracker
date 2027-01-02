import 'dart:async';

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/settings/domain/entities/lock_setting.dart';
import 'package:app/features/settings/presentation/state/lock_desk.dart';
import 'package:app/features/settings/presentation/widgets/lock_parts.dart';
import 'package:app/features/settings/presentation/widgets/lock_windows.dart';
import 'package:app/features/settings/presentation/widgets/pause_window.dart';
import 'package:app/l10n/app_localizations.dart';

/// Settings: today only the switch of the app lock (FEAT-157).
class SettingsPage extends ReadingStatefulWidget {
  const SettingsPage({required this.onBack, super.key});

  final VoidCallback onBack;

  @override
  ReadingState<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends ReadingState<SettingsPage> {
  /// While the app was away, the pause can have ended.
  late final AppLifecycleListener _return = AppLifecycleListener(
    onResume: () => ref.read(lockDeskProvider.notifier).read(),
  );
  bool _asking = false, _seen = false;

  @override
  void initState() {
    super.initState();
    _return.binding;
  }

  /// The menu keeps the page while another one is shown, so each time it is
  /// seen again the engine is asked.
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final seen = TickerMode.valuesOf(context).enabled;
    if (seen && !_seen) {
      scheduleMicrotask(() {
        if (mounted) unawaited(ref.read(lockDeskProvider.notifier).read());
      });
    }
    _seen = seen;
  }

  @override
  void dispose() {
    _return.dispose();
    super.dispose();
  }

  /// From the tap on the switch to the answer; a second tap waits for nothing.
  Future<void> _flip(LockSetting now) async {
    if (_asking) return;
    _asking = true;
    try {
      final words = AppLocalizations.of(context);
      final desk = ref.read(lockDeskProvider.notifier);
      if (now.pausedUntil != null) return await desk.resume(words);
      if (!now.isOn) return await desk.turnOn(words, _prove);
      final way = await askLockWay(context);
      if (way == null || !mounted) return;
      if (way == LockWay.pause) {
        final minutes = await askPause(context);
        if (minutes != null) await desk.pause(minutes, words, _prove);
      } else if (await askOff(context) ?? false) {
        await desk.turnOff(words, _prove);
      }
    } finally {
      _asking = false;
    }
  }

  Future<bool> _prove(String reason) async =>
      mounted && await AppLock.prove(context, reason);

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final (:setting, :failed) = ref.watch(lockDeskProvider);
    return ColoredBox(
      color: AppColor.canvas,
      child: Column(
        children: [
          SettingsBar(onBack: widget.onBack),
          Expanded(
            child: Stack(
              children: [
                ListView(
                  padding: const EdgeInsets.all(AppSpace.m),
                  children: [
                    Padding(
                      padding: const EdgeInsetsDirectional.only(
                        start: AppSpace.xs,
                        bottom: AppSpace.s,
                      ),
                      child: Text(
                        words.settingsPrivacy.toUpperCase(),
                        semanticsLabel: words.settingsPrivacy,
                        style: AppText.caption.copyWith(
                          color: AppColor.slate,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ),
                    _card(words, setting, failed: failed),
                  ],
                ),
                const Positioned(
                  left: AppSpace.m,
                  right: AppSpace.m,
                  bottom: AppSpace.m,
                  child: _Line(),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _card(
    AppLocalizations words,
    LockSetting? setting, {
    required bool failed,
  }) => AppCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        ConstrainedBox(
          constraints: const BoxConstraints(minHeight: AppSize.touch),
          child: Row(
            spacing: AppSpace.m,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(words.lockRow, style: LockText.title),
                    Text(words.lockRowHelp, style: LockText.help),
                  ],
                ),
              ),
              if (setting != null)
                LockSwitch(isOn: setting.asks, onTap: () => _flip(setting)),
            ],
          ),
        ),
        if (failed)
          _Box(
            words.lockNotRead,
            front: AppColor.error,
            back: AppColor.errorSoft,
            action: words.tryAgain,
            onAct: ref.read(lockDeskProvider.notifier).read,
          ),
        if (setting?.pausedUntil case final end?)
          _Box(
            words.lockPausedUntil(endWords(end, ref.read(lockClockProvider)())),
            front: AppColor.warning,
            back: AppColor.warningSoft,
            action: words.lockResume,
            onAct: () => _flip(setting!),
          ),
        if (!(setting?.isOn ?? true))
          _Box(
            words.lockOffNote,
            front: AppColor.error,
            back: AppColor.errorSoft,
          ),
      ],
    ),
  );
}

/// What holds now: paused, off, or not known; with at most one button.
class _Box extends StatelessWidget {
  const _Box(
    this.text, {
    required this.front,
    required this.back,
    this.action,
    this.onAct,
  });

  final String text;
  final Color front;
  final Color back;
  final String? action;
  final VoidCallback? onAct;

  @override
  Widget build(BuildContext context) => Material(
    color: back,
    borderRadius: BorderRadius.circular(AppRadius.button),
    child: Padding(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.m,
        vertical: AppSpace.xs,
      ),
      child: Wrap(
        alignment: WrapAlignment.spaceBetween,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
            child: Text(
              text,
              style: (action == null ? LockText.body : LockText.bodyStrong)
                  .copyWith(color: front),
            ),
          ),
          if (action case final action?) LockLink(action, onTap: onAct!),
        ],
      ),
    ),
  );
}

/// What was just done.
class _Line extends ReadingWidget {
  const _Line();

  @override
  Widget build(BuildContext context, StateReader ref) =>
      switch (ref.watch(toastProvider)) {
        final toast? => ToastBox(toast.text),
        null => const SizedBox.shrink(),
      };
}
