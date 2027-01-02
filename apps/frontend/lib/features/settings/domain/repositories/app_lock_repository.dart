import 'package:app/features/settings/domain/entities/lock_setting.dart';

/// Thrown when the engine gave no proper answer. A change is then not stored.
class LockFault implements Exception {
  const LockFault();
}

/// Each change gives back how the lock is now.
abstract interface class AppLockRepository {
  Future<LockSetting> read();
  Future<LockSetting> turn({required bool on});
  Future<LockSetting> pause(int minutes);
  Future<LockSetting> resume();
}
