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
  _Start _start = _Start()..failed = true; // nothing runs yet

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
  /// only when the first one has stopped; a slow one is waited for again, and gets
  /// another certificate when there was none.
  Future<String> start({required bool release}) async {
    if (!_isOver(_start)) {
      if (_start.noLock) {
        if (_noIdentity.existsSync()) _noIdentity.deleteSync();
        unawaited(_makeLock(_start));
      }
      return _wait(_start);
    }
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
    _forgetOldFolders();
    _door = null;
    final own = _start = _Start();
    // Side by side: the engine loads its parts as long as the phone needs for it.
    unawaited(_makeLock(own));
    unawaited(
      run({
        'DKBT_DATA_DIR': dataDir.path,
        'DKBT_BUILD': release ? 'release' : 'debug',
      }).onError((_, _) {
        own.failed = true;
        _leaveNoKey(own);
      }),
    );
    return _wait(own);
  }

  /// The one place that decides whether a start is over: another one runs, the
  /// engine could not start, or it has stopped. Then nothing is trusted for it.
  bool _isOver(_Start own) =>
      !identical(own, _start) || own.failed || _stopped.existsSync();

  /// The engine deletes its key when it stops; this is for one that came after
  /// that, or for an engine that never ran.
  void _leaveNoKey(_Start own) {
    if (identical(own, _start) && _isOver(own)) _delete(_identity);
  }

  /// The engine waits for its certificate, or for the sign that there is none.
  ///
  /// The phone can need any time, and meanwhile the engine can end and another
  /// one start. So each start has a folder of its own, and only the app moves
  /// the finished file to its engine, in one step with the trust. A late one
  /// belongs to nobody and is deleted.
  Future<void> _makeLock(_Start own) async {
    own.noLock = own.full = false;
    final folder = Directory(
      '${dataDir.path}/run/$_ofOneStart${DateTime.now().microsecondsSinceEpoch}',
    );
    try {
      final certificate = await newLock(folder);
      if (_isOver(own)) return;
      trust(certificate);
      File('${folder.path}/run/identity').renameSync(_identity.path);
      own.trusted = true;
    } on Object {
      own.noLock = true;
      if (_isOver(own)) return;
      own.full = _isFull(); // before the folder goes and leaves a little space
      try {
        _noIdentity.createSync(recursive: true);
      } on FileSystemException {
        // Without the sign the engine ends after its own waiting time.
      }
    } finally {
      _leaveNoKey(own);
      _delete(folder);
    }
  }

  /// A start that was cut off can leave its folder, with a key that nobody uses.
  void _forgetOldFolders() {
    final all = Directory('${dataDir.path}/run');
    if (!all.existsSync()) return;
    all
        .listSync()
        .whereType<Directory>()
        .where((one) => one.path.startsWith('${all.path}/$_ofOneStart'))
        .forEach(_delete);
  }

  void _delete(FileSystemEntity one) {
    try {
      if (one.existsSync()) one.deleteSync(recursive: true);
    } on FileSystemException {
      // The phone or the engine works on it at this moment, and deletes it then.
    }
  }

  static const _ofOneStart = 'start-';

  /// Whether the phone has no place for what a certificate takes:
  /// Android tells only that the certificate was not written, not why.
  bool _isFull() {
    final small = File('${dataDir.path}/run/space');
    try {
      small
        ..createSync(recursive: true)
        ..writeAsBytesSync(List.filled(_asked, 0), flush: true);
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

  /// Two folders and a file, each in a block of 4096 bytes, and one to spare.
  static const _asked = 4 * 4096;

  /// ENOSPC and EDQUOT of Android and Linux.
  static const _noSpace = 28;
  static const _overQuota = 122;

  Future<String> _wait(_Start own) async {
    final clock = Stopwatch()..start();
    var next = Duration.zero;
    while (clock.elapsed < limit) {
      if (_isOver(own)) break;
      if (own.trusted && door != null && clock.elapsed >= next) {
        final version = await _health();
        if (version != null) return version;
        next = clock.elapsed + poll;
      }
      await Future<void>.delayed(look);
    }
    // Without a certificate the phone may be full, and its fault can come later.
    throw EngineNotReady(
      _full.existsSync() || own.full || (!own.trusted && _isFull())
          ? storageFull
          : own.noLock
          ? 'no_certificate'
          : own.failed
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

/// What one start has met so far. A late answer changes only its own start.
class _Start {
  bool failed = false;
  bool trusted = false;
  bool noLock = false;
  bool full = false;
}

/// The empty file the engine leaves, and the word for the log, when the phone has too little free space.
const storageFull = 'storage_full';

class EngineNotReady implements Exception {
  const EngineNotReady(this.reason);

  /// A fixed word for the log: no_certificate, not_started, stopped, no_answer or [storageFull].
  final String reason;
}
