import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

/// Starts the engine and gives access to it.
///
/// Design: the app starts the engine, reads the one-time key file once, deletes
/// it, and asks `getHealth` every 200 ms for up to 15 seconds.
class Engine {
  Engine({
    required this.dataDir,
    required this.run,
    http.Client? client,
    this.port = 5000,
    this.poll = const Duration(milliseconds: 200),
    this.limit = const Duration(seconds: 15),
  }) : _client = client ?? http.Client();

  final Directory dataDir;

  /// Starts the engine on its own thread. It completes at once while the engine
  /// keeps running, so only an error means that the engine did not start.
  final Future<void> Function(Map<String, String> environment) run;
  final int port;
  final Duration poll;
  final Duration limit;
  final http.Client _client;
  String? _nonce;

  File get _keyFile => File('${dataDir.path}/run/nonce');

  /// Completes with the contract version when the engine is ready.
  Future<String> start({required bool release}) async {
    if (_keyFile.existsSync()) _keyFile.deleteSync();
    _nonce = null;
    var failed = false;
    unawaited(
      run({
        'DKBT_DATA_DIR': dataDir.path,
        'DKBT_PORT': '$port',
        'DKBT_BUILD': release ? 'release' : 'debug',
      }).onError((_, _) => failed = true),
    );
    final clock = Stopwatch()..start();
    while (clock.elapsed < limit) {
      if (failed) break;
      final version = await _health();
      if (version != null) return version;
      await Future<void>.delayed(poll);
    }
    throw const EngineNotReady();
  }

  Future<String?> _health() async {
    if (_nonce == null) {
      if (!_keyFile.existsSync()) return null;
      _nonce = _keyFile.readAsStringSync();
      _keyFile.deleteSync();
    }
    try {
      final answer = await _client
          .get(
            Uri.parse('http://127.0.0.1:$port/health'),
            headers: {'X-DKBT-Nonce': _nonce!},
          )
          .timeout(const Duration(seconds: 2));
      if (answer.statusCode != 200) return null;
      final body = jsonDecode(answer.body) as Map<String, dynamic>;
      return body['status'] == 'ok' ? body['version'] as String : null;
    } on Exception {
      return null;
    }
  }
}

class EngineNotReady implements Exception {
  const EngineNotReady();
}
