import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:app/core/constants/app_settings.dart';
import 'package:app/core/network/web_client.dart' as http;

/// Starts the engine and gives access to it.
///
/// Design: the app starts the engine, reads the one-time key file once, deletes
/// it, and asks `getHealth` every 200 ms for up to 15 seconds. Before it, a new
/// certificate is made, and the app trusts nothing else.
class Engine {
  Engine({
    required this.dataDir,
    required this.run,
    required this.newLock,
    required this.client,
    this.port = AppSettings.enginePort,
    this.poll = AppSettings.startPoll,
    this.limit = AppSettings.startLimit,
  });

  final Directory dataDir;

  /// Starts the engine on its own thread. It completes at once while the engine
  /// keeps running, so only an error means that the engine did not start.
  final Future<void> Function(Map<String, String> environment) run;

  /// Leaves a new key and certificate for the engine, and [client] trusts only
  /// this certificate from then on.
  final Future<void> Function(Directory folder) newLock;
  final http.Client client;
  final int port;
  final Duration poll;
  final Duration limit;
  String? _nonce;
  bool _running = false;

  /// The one-time key of the running engine; only the API client asks for it.
  String get nonce {
    _readKey();
    return _nonce!;
  }

  /// An engine that started again has left a new key.
  void _readKey() {
    if (!_keyFile.existsSync()) return;
    _nonce = _keyFile.readAsStringSync();
    _keyFile.deleteSync();
  }

  File get _keyFile => File('${dataDir.path}/run/nonce');
  File get _stopped => File('${dataDir.path}/run/stopped');
  File get _full => File('${dataDir.path}/run/$storageFull');

  /// Completes with the contract version when the engine is ready.
  ///
  /// It can be called again after [EngineNotReady]. A second engine is started
  /// only when the first one has stopped; a slow one is waited for again.
  Future<String> start({required bool release}) async {
    if (_running && !_stopped.existsSync()) return _wait(() => false);
    for (final old in [_keyFile, _full, _stopped]) {
      if (old.existsSync()) old.deleteSync();
    }
    _nonce = null;
    _running = true;
    try {
      await newLock(dataDir);
    } on Exception {
      _running = false;
      throw const EngineNotReady('no_certificate');
    }
    var failed = false;
    unawaited(
      run({
        'DKBT_DATA_DIR': dataDir.path,
        'DKBT_PORT': '$port',
        'DKBT_BUILD': release ? 'release' : 'debug',
      }).onError((_, _) {
        failed = true;
        _running = false;
      }),
    );
    return _wait(() => failed);
  }

  Future<String> _wait(bool Function() failed) async {
    final clock = Stopwatch()..start();
    while (clock.elapsed < limit) {
      if (failed() || _stopped.existsSync()) break;
      final version = await _health();
      if (version != null) return version;
      await Future<void>.delayed(poll);
    }
    throw EngineNotReady(
      _full.existsSync()
          ? storageFull
          : failed()
          ? 'not_started'
          : _stopped.existsSync()
          ? 'stopped'
          : 'no_answer',
    );
  }

  Future<String?> _health() async {
    _readKey();
    if (_nonce == null) return null;
    try {
      final answer = await client
          .get(
            http.engineAddress(port, '/health'),
            headers: {'X-DKBT-Nonce': _nonce!},
          )
          .timeout(AppSettings.healthLimit);
      if (answer.statusCode != 200) return null;
      final body = jsonDecode(answer.body) as Map<String, dynamic>;
      return body['status'] == 'ok' ? body['version'] as String : null;
    } on Exception {
      return null;
    }
  }
}

/// The empty file the engine leaves, and the word for the log, when the phone has too little free space.
const storageFull = 'storage_full';

class EngineNotReady implements Exception {
  const EngineNotReady(this.reason);

  /// A fixed word for the log: no_certificate, not_started, stopped, no_answer or [storageFull].
  final String reason;
}
