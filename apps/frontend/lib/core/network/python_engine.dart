import 'package:serious_python/bridge.dart';
import 'package:serious_python/serious_python.dart';

import 'package:app/core/storage/secret_store.dart';

/// The way of the engine to the safe storage; it lives as long as the engine.
final PythonBridge _secrets = PythonBridge()
  ..messages.listen((question) async {
    _secrets.send(await const SecretStore().answer(question));
  });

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
