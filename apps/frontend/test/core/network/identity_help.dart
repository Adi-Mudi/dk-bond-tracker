/// The lock of the engine in a test: a new key and certificate each time, made
/// here by config/scripts/make_identity.sh and used once.
library;

import 'dart:io';

typedef Identity = ({String certificate, String both});

/// Valid for [address] only, in the same form as the phone makes it.
Future<Identity> newIdentity([String address = 'IP:127.0.0.1']) async {
  final made = await Process.run('bash', [
    '../../config/scripts/make_identity.sh',
    address,
  ]);
  if (made.exitCode != 0) throw StateError('${made.stderr}');
  final both = made.stdout as String;
  final certificate = RegExp(
    '-----BEGIN CERT.+?-----END CERTIFICATE-----',
    dotAll: true,
  ).stringMatch(both)!;
  return (certificate: '$certificate\n', both: both);
}

/// For an engine that reads no certificate: only the file is there.
Future<List<int>> emptyIdentity(Directory folder) async {
  File('${folder.path}/run/identity').createSync(recursive: true);
  return const [];
}

/// Puts both where the engine reads them once; returns the certificate.
Future<String> giveIdentity(Directory folder) async {
  final made = await newIdentity();
  final file = File('${folder.path}/run/identity');
  await file.create(recursive: true);
  await file.writeAsString(made.both);
  return made.certificate;
}
