import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:app/core/constants/app_settings.dart';
import 'package:app/core/network/web_client.dart' as http;

/// Starts the engine and gives access to it.
///
/// Design: the app starts the engine, which opens a free port of the phone. The
/// app looks for the port all the time, reads it and the one-time key once,
/// deletes both files, and asks `getHealth` every 200 ms for up to 15 seconds.
/// Meanwhile a new certificate is made. The engine opens no port without it, and
/// the app asks nobody before it trusts this certificate and nothing else.
class Engine {
  Engine({
    required this.dataDir,
    required this.run,
    required this.newLock,
    required this.trust,
    required this.client,
    this.look = AppSettings.startLook,
    this.poll = AppSettings.startPoll,
    this.limit = AppSettings.startLimit,
  });

  final Directory dataDir;

  /// Starts the engine on its own thread. It completes at once while the engine
  /// keeps running, so only an error means that the engine did not start.
  final Future<void> Function(Map<String, String> environment) run;

  /// Makes a new key and certificate, leaves both in `run/identity` of the given
  /// folder, and completes with the certificate alone.
  final Future<List<int>> Function(Directory folder) newLock;

  /// From then on [client] trusts only this certificate.
  final void Function(List<int> certificate) trust;
  final http.Client client;

  /// A look at the files of the engine costs almost nothing, a question does.
  final Duration look;
  final Duration poll;
  final Duration limit;
  http.EngineDoor? _door;
  bool _running = false;

  /// What this start has met so far.
  bool _failed = false;
  bool _trusted = false;
  bool _noLock = false;
  Future<void> _making = Future.value();

  /// The port and the key of the running engine; only the API client asks for them.
  /// Null: no engine has told its port yet.
  http.EngineDoor? get door {
    _readDoor();
    return _door;
  }

  /// An engine that started again has left a new port and a new key. The port is
  /// the last file it writes: before a proper one is there, nothing is read or
  /// deleted, and no other port is ever tried.
  void _readDoor() {
    if (!_portFile.existsSync() || !_keyFile.existsSync()) return;
    final port = int.tryParse(_portFile.readAsStringSync());
    if (port == null || port < 1024 || port > 65535) return;
    _door = (port: port, nonce: _keyFile.readAsStringSync());
    _portFile.deleteSync();
    _keyFile.deleteSync();
  }

  File get _portFile => File('${dataDir.path}/run/port');
  File get _keyFile => File('${dataDir.path}/run/nonce');
  File get _stopped => File('${dataDir.path}/run/stopped');
  File get _identity => File('${dataDir.path}/run/identity');
  File get _noIdentity => File('${dataDir.path}/run/no_identity');
  File get _full => File('${dataDir.path}/run/$storageFull');

  /// Completes with the contract version when the engine is ready.
  ///
  /// It can be called again after [EngineNotReady]. A second engine is started
  /// only when the first one has stopped; a slow one is waited for again.
  Future<String> start({required bool release}) async {
    if (_running && !_stopped.existsSync()) return _wait();
    for (final old in [
      _portFile,
      _keyFile,
      _full,
      _stopped,
      _identity,
      _noIdentity,
    ]) {
      if (old.existsSync()) old.deleteSync();
    }
    _door = null;
    _running = true;
    _failed = _trusted = _noLock = false;
    // Side by side: the engine loads its parts as long as the phone needs for it.
    _making = _makeLock();
    unawaited(
      run({
        'DKBT_DATA_DIR': dataDir.path,
        'DKBT_BUILD': release ? 'release' : 'debug',
      }).onError((_, _) {
        _failed = true;
        _running = false;
      }),
    );
    return _wait();
  }

  /// The engine waits for its certificate, or for the sign that there is none.
  Future<void> _makeLock() async {
    try {
      trust(await newLock(dataDir));
      _trusted = true;
    } on Exception {
      _noLock = true;
      try {
        _noIdentity.createSync(recursive: true);
      } on FileSystemException {
        // Without the sign the engine ends after its own waiting time.
      }
    }
  }

  /// Whether the phone has no place for a small file in the folder of the start:
  /// Android tells only that the certificate was not written, not why.
  bool _isFull() {
    final small = File('${dataDir.path}/run/space');
    try {
      small
        ..createSync(recursive: true)
        ..writeAsBytesSync(List.filled(4096, 0), flush: true);
      return false;
    } on FileSystemException catch (e) {
      return const [_noSpace, _overQuota].contains(e.osError?.errorCode);
    } finally {
      try {
        small.deleteSync();
      } on FileSystemException {
        // It was never there, or the next start writes over it.
      }
    }
  }

  /// ENOSPC and EDQUOT of Android and Linux.
  static const _noSpace = 28;
  static const _overQuota = 122;

  Future<String> _wait() async {
    final clock = Stopwatch()..start();
    var next = Duration.zero;
    while (clock.elapsed < limit) {
      if (_failed || _stopped.existsSync()) break;
      if (_trusted && door != null && clock.elapsed >= next) {
        final version = await _health();
        if (version != null) return version;
        next = clock.elapsed + poll;
      }
      await Future<void>.delayed(look);
    }
    // A certificate that comes late would belong to no start, so it is waited for.
    await _making.timeout(limit, onTimeout: () {});
    throw EngineNotReady(
      _full.existsSync() || (_noLock && _isFull())
          ? storageFull
          : _noLock
          ? 'no_certificate'
          : _failed
          ? 'not_started'
          : _stopped.existsSync()
          ? 'stopped'
          : 'no_answer',
    );
  }

  Future<String?> _health() async {
    final at = door;
    if (at == null) return null;
    try {
      final answer = await client
          .get(
            http.engineAddress(at.port, '/health'),
            headers: {'X-DKBT-Nonce': at.nonce},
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
