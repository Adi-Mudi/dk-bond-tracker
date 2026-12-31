import 'dart:convert';

import 'package:app/core/storage/secret_store.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
// ignore: depend_on_referenced_packages, the plugin's own part for tests
import 'package:flutter_secure_storage_platform_interface/flutter_secure_storage_platform_interface.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  Future<Map<String, dynamic>> ask(Map<String, Object?> question) async {
    final answer = await const SecretStore().answer(
      utf8.encode(jsonEncode({'id': 4, ...question})),
    );
    return jsonDecode(utf8.decode(answer)) as Map<String, dynamic>;
  }

  test('put, get and delete', () async {
    FlutterSecureStorage.setMockInitialValues({});
    const name = 'google_token';
    expect(await ask({'do': 'get', 'name': name}), {
      'id': 4,
      'ok': true,
      'value': null,
    });
    await ask({'do': 'put', 'name': name, 'value': 'secret'});
    expect((await ask({'do': 'get', 'name': name}))['value'], 'secret');
    await ask({'do': 'delete', 'name': name});
    expect((await ask({'do': 'get', 'name': name}))['value'], null);
  });

  test('a wrong question is refused', () async {
    FlutterSecureStorage.setMockInitialValues({'x': 'secret'});
    for (final question in [
      {'do': 'list', 'name': 'x'},
      {'do': 'get', 'name': '../x'},
      {'do': 'get'},
      {'do': 'put', 'name': 'x'},
    ]) {
      expect(await ask(question), {'id': 4, 'ok': false, 'value': null});
    }
    expect((await ask({'do': 'get', 'name': 'x'}))['value'], 'secret');
  });

  Future<Map<String, String>> all() => const FlutterSecureStorage().readAll();

  test(
    'a store without a version keeps every entry and gets version 1',
    () async {
      FlutterSecureStorage.setMockInitialValues({
        'token': 'old',
        'key': 'same',
      });
      expect((await ask({'do': 'get', 'name': 'token'}))['value'], 'old');
      expect(await all(), {
        'token': 'old',
        'key': 'same',
        SecretStore.versionName: '1',
      });
      await ask({'do': 'put', 'name': 'token', 'value': 'new'});
      expect(await all(), {
        'token': 'new',
        'key': 'same',
        SecretStore.versionName: '1',
      });
    },
  );

  for (final version in ['2', '-1', 'x', '']) {
    test('a store of version "$version" is left alone', () async {
      final before = {'token': 'old', SecretStore.versionName: version};
      FlutterSecureStorage.setMockInitialValues({...before});
      for (final question in [
        {'do': 'get', 'name': 'token'},
        {'do': 'put', 'name': 'token', 'value': 'new'},
        {'do': 'delete', 'name': 'token'},
      ]) {
        expect(await ask(question), {'id': 4, 'ok': false, 'value': null});
      }
      expect(await all(), before);
    });
  }

  test('the engine cannot ask for the version', () async {
    FlutterSecureStorage.setMockInitialValues({SecretStore.versionName: '1'});
    for (final question in [
      {'do': 'get', 'name': SecretStore.versionName},
      {'do': 'put', 'name': SecretStore.versionName, 'value': '0'},
      {'do': 'delete', 'name': SecretStore.versionName},
    ]) {
      expect(await ask(question), {'id': 4, 'ok': false, 'value': null});
    }
    expect(await all(), {SecretStore.versionName: '1'});
  });

  test('a fault of the storage gives no text away', () async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
          const MethodChannel('plugins.it_nomads.com/flutter_secure_storage'),
          (_) => throw PlatformException(code: 'x', message: 'secret'),
        );
    FlutterSecureStoragePlatform.instance = MethodChannelFlutterSecureStorage();
    expect(await ask({'do': 'get', 'name': 'x'}), {
      'id': 4,
      'ok': false,
      'value': null,
    });
  });
}
