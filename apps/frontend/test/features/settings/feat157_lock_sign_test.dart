// traces: FEAT-157
// The sign of an open lock: it only tells the start to wait for the engine, and
// never opens the app by itself.
import 'dart:io';

import 'package:app/core/storage/lock_sign.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/domain/repositories/app_lock_repository.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../core/network/contract_engine.dart';

void main() {
  late Directory folder;
  late ContractEngine engine;
  late LockSign sign;
  setUp(() {
    folder = Directory.systemTemp.createTempSync('feat157-sign-');
    addTearDown(() => folder.deleteSync(recursive: true));
    engine = ContractEngine();
    sign = LockSign(() async => folder);
  });

  /// The app as it starts: a new store each time.
  AppLockStore start() => AppLockStore(engine.api(), sign);
  int questions() => engine.of('getPrefs').length;

  test(
    'FEAT157 TC37 without the sign the start is locked and asks no engine',
    () async {
      engine.lockOn = false; // even then: a lost sign costs one question only
      final lock = start();
      expect((await lock.mayOpen(), questions()), (false, 0));
      expect((await lock.mayOpen(), questions()), (true, 1)); // the next return
      expect(await sign.stands(), isTrue); // and the next start is right again
    },
  );

  test('FEAT157 TC37 the sign follows each answer of the engine', () async {
    final lock = start();
    await lock.pause(60);
    expect(await sign.stands(), isTrue);
    await lock.resume();
    expect(await sign.stands(), isFalse);
    await lock.turn(on: false);
    expect(await sign.stands(), isTrue);
    expect(await start().mayOpen(), isTrue);
    await lock.turn(on: true);
    expect(await sign.stands(), isFalse);
  });

  test('FEAT157 TC37 the sign alone opens nothing', () async {
    await sign.keep(stands: true);
    expect((await start().mayOpen(), questions()), (false, 1));
    expect(await sign.stands(), isFalse, reason: 'the pause is over');

    await sign.keep(stands: true);
    engine.missing.add('getPrefs');
    await expectLater(start().mayOpen(), throwsA(isA<LockFault>()));
  });

  test('FEAT157 TC37 a folder that cannot be used is no sign', () async {
    for (final broken in <Future<Directory> Function()>[
      () async => throw const FileSystemException('no folder'),
      () async => Directory('${folder.path}/is/not/there'),
    ]) {
      final sign = LockSign(broken);
      await sign.keep(stands: true);
      await sign.keep(stands: false);
      expect(await sign.stands(), isFalse);
    }
  });
}
