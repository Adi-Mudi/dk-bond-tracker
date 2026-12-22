import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Keeps the secrets of the engine in the Keystore-backed storage of the phone
/// and answers its questions (design D6-4; the engine's side: shared/secrets).
class SecretStore {
  const SecretStore([
    this._storage = const FlutterSecureStorage(
      // A fault must not empty the storage in silence.
      aOptions: AndroidOptions(resetOnError: false),
    ),
  ]);

  final FlutterSecureStorage _storage;

  static final _name = RegExp(r'^[a-z][a-z0-9_]{0,39}$');

  /// One question in, one answer out. An error is only "not ok": no text that could hold a secret.
  Future<Uint8List> answer(Uint8List question) async {
    final ask = jsonDecode(utf8.decode(question)) as Map<String, dynamic>;
    var ok = false;
    String? value;
    try {
      final name = ask['name'] as String;
      if (_name.hasMatch(name)) {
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
}
