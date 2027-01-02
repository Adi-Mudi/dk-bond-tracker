import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/storage/phone_lock.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/settings/domain/entities/lock_setting.dart';
import 'package:app/features/settings/domain/repositories/app_lock_repository.dart';

/// The app lock in the settings of the engine, its only place.
class AppLockStore implements AppLockRepository {
  const AppLockStore(this._api);

  final EngineApi _api;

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

  static Future<LockSetting> _ask(Future<Answer<Prefs>> Function() ask) async {
    try {
      final prefs = (await ask()).value;
      return LockSetting(
        isOn: prefs.biometricLock,
        pausedUntil: switch (prefs.lockPausedUntil) {
          final end? => DateTime.parse(end),
          null => null,
        },
      );
    } on ApiFailure {
      throw const LockFault();
    } on FormatException {
      throw const LockFault();
    }
  }
}

final appLockRepositoryProvider = SharedProvider<AppLockRepository>(
  (ref) => AppLockStore(ref.watch(apiProvider)),
);

/// Whether the phone has a screen lock at all.
final screenLockProvider = SharedProvider<Future<bool> Function()>(
  (ref) => hasScreenLock,
);
