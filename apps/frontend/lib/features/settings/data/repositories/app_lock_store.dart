import 'dart:async';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/storage/lock_sign.dart';
import 'package:app/core/storage/phone_lock.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/settings/domain/entities/lock_setting.dart';
import 'package:app/features/settings/domain/repositories/app_lock_repository.dart';

/// The app lock in the settings of the engine, its only place. The sign only
/// says whether the start has to wait for the engine.
class AppLockStore implements AppLockRepository {
  AppLockStore(this._api, this._sign);

  final EngineApi _api;
  final LockSign? _sign;
  bool _isStart = true;

  @override
  Future<bool> mayOpen() async {
    final isStart = _isStart;
    _isStart = false;
    if (isStart && !(await _sign?.stands() ?? false)) return false;
    return !(await read()).asks;
  }

  @override
  Future<LockSetting> read() => _ask(_api.getPrefs);

  @override
  Future<LockSetting> turn({required bool on}) =>
      _keep(UpdatePrefsRequest(biometricLock: on));

  @override
  Future<LockSetting> pause(int minutes) =>
      _keep(UpdatePrefsRequest(lockPauseMinutes: Sent(minutes)));

  @override
  Future<LockSetting> resume() =>
      _keep(const UpdatePrefsRequest(lockPauseMinutes: Sent(null)));

  Future<LockSetting> _keep(UpdatePrefsRequest change) =>
      _ask(() => _api.updatePrefs(body: change));

  Future<LockSetting> _ask(Future<Answer<Prefs>> Function() ask) async {
    try {
      final prefs = (await ask()).value;
      final setting = LockSetting(
        isOn: prefs.biometricLock,
        pausedUntil: switch (prefs.lockPausedUntil) {
          final end? => DateTime.parse(end),
          null => null,
        },
      );
      unawaited(_sign?.keep(stands: !setting.asks));
      return setting;
    } on ApiFailure {
      throw const LockFault();
    } on FormatException {
      throw const LockFault();
    }
  }
}

final appLockRepositoryProvider = SharedProvider<AppLockRepository>(
  (ref) => AppLockStore(ref.watch(apiProvider), ref.watch(lockSignProvider)),
);

/// main() gives the real one; without it each start asks the owner.
final lockSignProvider = SharedProvider<LockSign?>((ref) => null);

/// Whether the phone has a screen lock at all.
final screenLockProvider = SharedProvider<Future<bool> Function()>(
  (ref) => hasScreenLock,
);
