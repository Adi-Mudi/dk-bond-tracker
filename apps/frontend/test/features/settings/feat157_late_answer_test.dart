// An answer that was asked for before a change must not undo it on the page
// (FEAT-157).
import 'dart:async';

import 'package:app/core/utils/state.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/domain/entities/lock_setting.dart';
import 'package:app/features/settings/domain/repositories/app_lock_repository.dart';
import 'package:app/features/settings/presentation/state/lock_desk.dart';
import 'package:app/l10n/app_localizations_en.dart';
import 'package:flutter_test/flutter_test.dart';

class _Lock implements AppLockRepository {
  final first = Completer<LockSetting>();

  @override
  Future<LockSetting> read() => first.future;

  @override
  Future<bool> mayOpen() async => false;

  @override
  Future<LockSetting> turn({required bool on}) async =>
      LockSetting(isOn: on, pausedUntil: null);

  @override
  Future<LockSetting> pause(int minutes) => throw const LockFault();

  @override
  Future<LockSetting> resume() => throw const LockFault();
}

void main() {
  for (final fails in [false, true]) {
    test(
      'FEAT157 TC36 a late answer changes nothing, failed: $fails',
      () async {
        final lock = _Lock();
        final box = StateBox(
          overrides: [appLockRepositoryProvider.overrideWithValue(lock)],
        );
        addTearDown(box.dispose);
        final desk = box.read(lockDeskProvider.notifier);
        final late = desk.read();
        await desk.turnOff(AppLocalizationsEn(), (_) async => true);
        expect(box.read(lockDeskProvider).setting?.isOn, isFalse);
        if (fails) {
          lock.first.completeError(const LockFault());
        } else {
          lock.first.complete(const LockSetting(isOn: true, pausedUntil: null));
        }
        await late;
        expect(box.read(lockDeskProvider).setting?.isOn, isFalse);
        expect(box.read(lockDeskProvider).failed, isFalse);
      },
    );
  }
}
