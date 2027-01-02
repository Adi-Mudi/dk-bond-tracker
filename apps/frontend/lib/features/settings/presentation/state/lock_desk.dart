import 'dart:async';

import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/domain/entities/lock_setting.dart';
import 'package:app/features/settings/domain/repositories/app_lock_repository.dart';
import 'package:app/l10n/app_localizations.dart';

/// The clock of the phone, for the end of a pause.
final lockClockProvider = SharedProvider<DateTime Function()>(
  (ref) => DateTime.now,
);

/// [setting] is null until the engine answered; [failed] when it gave no answer.
typedef LockView = ({LockSetting? setting, bool failed});

/// Asks the owner in the window of Android, with this reason.
typedef Proof = Future<bool> Function(String reason);

/// What the Settings page knows of the app lock and does with it.
class LockDesk extends Store<LockView> {
  Timer? _end;
  bool _busy = false;

  /// A read that began before a change is too old to be shown.
  int _changes = 0;

  @override
  LockView build() {
    ref.onDispose(() => _end?.cancel());
    return (setting: null, failed: false);
  }

  /// Asks the engine; the page does this each time it opens or comes back.
  Future<void> read() async {
    final asked = _changes;
    try {
      final now = await ref.read(appLockRepositoryProvider).read();
      if (asked == _changes) _show(now);
    } on LockFault {
      if (ref.mounted && asked == _changes) {
        state = (setting: null, failed: true);
      }
    }
  }

  void _show(LockSetting now) {
    if (!ref.mounted) return;
    state = (setting: now, failed: false);
    _end?.cancel();
    final end = now.pausedUntil;
    if (end == null) return;
    // The engine says when the pause is over, so it is asked again at its end.
    const soon = Duration(seconds: 1);
    final left = end.difference(ref.read(lockClockProvider)());
    _end = Timer(left < soon ? soon : left, read);
  }

  Future<void> pause(int minutes, AppLocalizations words, Proof prove) =>
      _change(
        (lock) => lock.pause(minutes),
        words.lockIsPaused,
        words,
        proof: () => prove(words.lockAskPause),
      );

  Future<void> turnOff(AppLocalizations words, Proof prove) => _change(
    (lock) => lock.turn(on: false),
    words.lockIsOff,
    words,
    proof: () => prove(words.lockAskOff),
  );

  Future<void> turnOn(AppLocalizations words, Proof prove) => _change(
    (lock) => lock.turn(on: true),
    words.lockIsOn,
    words,
    proof: () => prove(words.lockAskOn),
  );

  /// Makes the app safer, so nobody is asked.
  Future<void> resume(AppLocalizations words) =>
      _change((lock) => lock.resume(), words.lockIsOn, words);

  /// One change at a time; without the proof nothing is sent.
  Future<void> _change(
    Future<LockSetting> Function(AppLockRepository lock) send,
    String done,
    AppLocalizations words, {
    Future<bool> Function()? proof,
  }) async {
    if (_busy) return;
    _busy = true;
    final toast = ref.read(toastProvider.notifier);
    try {
      if (proof != null && !await proof()) {
        if (!await ref.read(screenLockProvider)()) {
          toast.show(words.lockNoScreenLock);
        }
        return;
      }
      if (!ref.mounted) return;
      final now = await send(ref.read(appLockRepositoryProvider));
      _changes++;
      _show(now);
      toast.show(done);
    } on LockFault {
      toast.show(words.lockNotChanged);
      if (ref.mounted) await read();
    } finally {
      _busy = false;
    }
  }
}

final lockDeskProvider = StoreProvider<LockDesk, LockView>(LockDesk.new);
