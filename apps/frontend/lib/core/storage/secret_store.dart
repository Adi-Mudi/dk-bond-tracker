import 'dart:convert';
import 'dart:typed_data';

import 'package:app/core/constants/app_settings.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Keeps the secrets of the engine in the Keystore-backed storage of the phone
/// and answers its questions (design D6-4; the engine's side: shared/secrets).
class SecretStore {
  const SecretStore([
    this._storage = const FlutterSecureStorage(
      // A fault must not empty the storage in silence.
      aOptions: AndroidOptions(resetOnError: AppSettings.emptySecretsOnAFault),
    ),
  ]);

  final FlutterSecureStorage _storage;

  static final _name = RegExp(r'^[a-z][a-z0-9_]{0,39}$');

  /// Which form the entries have. The engine cannot ask for this name: `#` is no part of [_name].
  static const versionName = '#version';

  /// One step for each version, the first makes version 1 of a store without a version.
  /// A new form of the entries is a new step at the end; a step may run twice, so it changes nothing the second time.
  static final _steps = <Future<void> Function(FlutterSecureStorage)>[
    (_) async {}, // the entries of the first releases stay as they are
  ];

  /// One question in, one answer out. An error is only "not ok": no text that could hold a secret.
  Future<Uint8List> answer(Uint8List question) async {
    final ask = jsonDecode(utf8.decode(question)) as Map<String, dynamic>;
    var ok = false;
    String? value;
    try {
      final name = ask['name'] as String;
      if (_name.hasMatch(name)) {
        await _bringUpToDate();
        switch (ask['do']) {
          case 'get':
            value = await _storage.read(key: name);
            ok = true;
          case 'put':
            await _storage.write(key: name, value: ask['value'] as String);
            ok = true;
          case 'delete':
            await _storage.delete(key: name);
            ok = true;
        }
      }
      // A question with a wrong form gives an Error, a fault of the storage an Exception.
      // ignore: avoid_catches_without_on_clauses
    } catch (_) {
      ok = false;
    }
    return utf8.encode(jsonEncode({'id': ask['id'], 'ok': ok, 'value': value}));
  }

  /// The version is written after its step, so a stop in between repeats the step. A store of a newer app is left alone.
  Future<void> _bringUpToDate() async {
    var version = int.parse(await _storage.read(key: versionName) ?? '0');
    if (version < 0 || version > _steps.length) {
      throw const FormatException('unknown version of the store');
    }
    while (version < _steps.length) {
      await _steps[version](_storage);
      version++;
      await _storage.write(key: versionName, value: '$version');
    }
  }
}
