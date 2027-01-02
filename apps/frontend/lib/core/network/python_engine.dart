import 'dart:io';

import 'package:flutter/services.dart';
import 'package:serious_python/bridge.dart';
import 'package:serious_python/serious_python.dart';

import 'package:app/core/storage/secret_store.dart';

/// The way of the engine to the safe storage; it lives as long as the engine.
final PythonBridge _secrets = PythonBridge()
  ..messages.listen((question) async {
    _secrets.send(await const SecretStore().answer(question));
  });

/// Android makes a new key and certificate for one start of the engine, and
/// leaves both in `run/identity` of [folder]; the app gets only the certificate (ADR-0068).
Future<List<int>> newIdentity(Directory folder) async {
  final made = await const MethodChannel('dkbt/phone')
      .invokeMethod<String>('identity', {'folder': folder.path});
  return made!.codeUnits;
}

/// Runs the Python engine inside the app; the one door to its library.
Future<void> runPython(Map<String, String> environment) async {
  final problem = await SeriousPython.run(
    environmentVariables: {
      ...environment,
      'DKBT_SECRETS_PORT': '${_secrets.port}',
    },
  );
  if (problem != null) throw StateError(problem);
}
