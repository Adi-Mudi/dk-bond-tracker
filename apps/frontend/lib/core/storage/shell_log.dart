import 'dart:convert';
import 'dart:io';

import 'package:app/core/constants/app_settings.dart';
import 'package:crypto/crypto.dart';
import 'package:flutter/foundation.dart';

/// The app's own log next to the engine's: JSON lines in files/logs/shell.jsonl, on the phone only
/// (HO-OBS-04; events: observability/telemetry-plan.json "app shell"). A fault of the log never disturbs the app.
class ShellLog {
  ShellLog({DateTime Function() clock = DateTime.now})
    : _clock = clock,
      _startedAt = _utc(clock());

  static const maxBytes = 1000 * 1000;
  static const _keep = AppSettings.startLogKept;
  static const _linesPerMinute = 100;
  static const _textLimit = 500;
  static const _stackLimit = 8000;
  static const _severity = {'DEBUG': 5, 'INFO': 9, 'WARNING': 13, 'ERROR': 17};

  /// An ISIN, one of India also when it touches a number or a word, and the one key
  /// of Google, as in the engine (shared/logging). Our own ids (ULID) hold no I,
  /// so they stay readable. (?=(…)) also finds one that begins inside another
  /// private value.
  static final _keys = RegExp(
    r'(?=(\b[A-Z]{2}[A-Z0-9]{9}[0-9]\b|IN[A-Z0-9]{9}[0-9]|'
    r'1//[\w\x80-\uffff-]+))',
  );

  /// The other key of Google, with every dot in it. Not in [_keys]: there each
  /// "ya29." would read the same letters again.
  static final _tokens = RegExp(r'ya29\.[\w.\x80-\uffff-]+');

  /// A whole word, with the rest of the address if it is one, and of every
  /// address that hangs on it. Each letter is read once, so a name longer than
  /// 64 letters leaves nothing and costs no time. Every sign from \x80 on counts
  /// as a letter, as in the engine.
  static final _words = RegExp(
    r"[\w.+'\x80-\uffff-]+(@[\w\x80-\uffff-]+\.[\w.\x80-\uffff-]+)*",
  );
  // The rest of a number that touches a hidden place, in front of it or behind
  // it, goes too.
  // \p{Nd} is a digit of any script, as \d is in the engine.
  static final _numbers = RegExp(
    r'(?<=\*\*\*)[\p{Nd},.]*\p{Nd}|'
    r'\p{Nd}[\p{Nd},.]*(?:\p{Nd}|(?=\*\*\*))',
    unicode: true,
  );

  final DateTime Function() _clock;
  final String _startedAt;
  final _waiting = <String>[];
  final _routes = <String>[];
  final _counts = <String, int>{};
  DateTime? _minute;
  File? _file;

  /// Hides private values first and cuts afterwards, so that no half of a value can stay.
  static String mask(String text, int limit) => _cut(_hide(text), limit);

  static String _cut(String safe, int limit) =>
      safe.length > limit ? safe.substring(0, limit) : safe;

  /// All masks look at the text as it came: an address that is taken out first
  /// would leave a half of the key beside it. The same as in the engine.
  static String _hide(String text) {
    final places = [
      for (final word in _words.allMatches(text))
        if (word[1] != null) (word.start, word.end),
      for (final token in _tokens.allMatches(text)) (token.start, token.end),
      for (final key in _keys.allMatches(text))
        (key.start, key.start + key[1]!.length),
    ]..sort((a, b) => a.$1.compareTo(b.$1));
    final kept = StringBuffer();
    var done = 0;
    for (final (start, end) in places) {
      if (start >= done) kept.write('${text.substring(done, start)}***');
      if (end > done) done = end;
    }
    return '$kept${text.substring(done)}';
  }

  /// A message can repeat what the owner typed, so its numbers go too. A foreign
  /// ISIN that touched a number stands alone only then, so it looks again.
  static String maskMessage(String text) =>
      _cut(_hide(_hide(text).replaceAll(_numbers, '#')), _textLimit);

  static String maskTrace(String text) => mask(text, _stackLimit);

  static String _utc(DateTime time) => DateTime.fromMillisecondsSinceEpoch(
    time.millisecondsSinceEpoch,
    isUtc: true,
  ).toIso8601String();

  /// Opens the file and deletes lines older than 7 days. Lines written before are not lost.
  void open(Directory data) {
    try {
      final file = File('${data.path}/logs/shell.jsonl');
      file.parent.createSync(recursive: true);
      if (file.existsSync()) {
        final oldest = _utc(_clock().subtract(_keep));
        _replace(file, (line) => _time(line).compareTo(oldest) >= 0);
      }
      _file = file;
      final lines = [..._waiting];
      _waiting.clear();
      lines.forEach(_append);
    } on FileSystemException {
      _file = null;
    }
  }

  void event(
    String level,
    String name, [
    Map<String, Object?> fields = const {},
  ]) {
    if (_tooMany(name)) return;
    _write(level, name, fields);
  }

  /// A page was opened. The names of the last ten are added to an error.
  void route(String name) {
    if (_routes.isNotEmpty && _routes.last == name) return;
    _routes.add(name);
    if (_routes.length > 10) _routes.removeAt(0);
    if (!kReleaseMode) event('DEBUG', 'screen_view', {'route': name});
  }

  /// `flutter_error` or `platform_error`.
  void error(String name, Object error, StackTrace? stack) {
    final type = '${error.runtimeType}';
    event('ERROR', name, {
      'fatal': false,
      'exceptionType': type,
      'message': maskMessage('$error'),
      'fingerprint': fingerprint(type, stack),
      'stack': maskTrace('${stack ?? ''}'),
      'breadcrumbs': [..._routes],
    });
  }

  /// The same fault gets the same short mark: type and the first three places in our code, without line numbers.
  static String fingerprint(String type, StackTrace? stack) {
    final places = RegExp(r'#\d+\s+(.+?) \((package:app/[^:)]+)')
        .allMatches('${stack ?? ''}')
        .take(3)
        .map((m) => '${m[2]}:${m[1]}');
    final text = [type, ...places].join('|');
    return sha256.convert(utf8.encode(text)).toString().substring(0, 12);
  }

  /// Above 100 lines a minute an event is only counted; the count is written with the next minute.
  bool _tooMany(String name) {
    final now = _clock();
    if (_minute == null || now.difference(_minute!).inSeconds.abs() >= 60) {
      final over = {
        for (final MapEntry(:key, :value) in _counts.entries)
          if (value > _linesPerMinute) key: value - _linesPerMinute,
      };
      _minute = now;
      _counts.clear();
      over.forEach((key, value) => _write('WARNING', key, {'count': value}));
    }
    return (_counts[name] = (_counts[name] ?? 0) + 1) > _linesPerMinute;
  }

  void _write(String level, String name, Map<String, Object?> fields) {
    final line = jsonEncode({
      'ts': _utc(_clock()),
      'level': level,
      'severityNumber': _severity[level],
      'event': name,
      'service': 'shell',
      'logSchema': 1,
      'startedAt': _startedAt,
      ...fields,
    });
    if (_file != null) {
      _append(line);
    } else if (_waiting.length < _linesPerMinute) {
      _waiting.add(line);
    }
  }

  void _append(String line) {
    try {
      final file = _file!;
      if (file.existsSync() && file.lengthSync() + line.length > maxBytes) {
        var skip = file.lengthSync() ~/ 2;
        _replace(file, (old) => (skip -= utf8.encode(old).length + 1) < 0);
      }
      file.writeAsStringSync('$line\n', mode: FileMode.append, flush: true);
    } on FileSystemException {
      // Storage full: the app goes on without the line.
    }
  }

  static void _replace(File file, bool Function(String line) keep) {
    final lines = const LineSplitter()
        .convert(utf8.decode(file.readAsBytesSync(), allowMalformed: true))
        .where(keep);
    final next = File('${file.path}.new')
      ..writeAsStringSync(lines.map((l) => '$l\n').join(), flush: true);
    next.renameSync(file.path);
  }

  static String _time(String line) =>
      RegExp(r'^\{"ts":"([^"]+)"').firstMatch(line)?[1] ?? '';

  /// Every error that nobody caught goes to the log; the app stays open.
  void catchErrors() {
    FlutterError.onError = (details) {
      if (!kReleaseMode) FlutterError.presentError(details);
      error('flutter_error', details.exception, details.stack);
    };
    PlatformDispatcher.instance.onError = (error, stack) {
      this.error('platform_error', error, stack);
      // In a release nothing is printed: the phone's own log is outside the app.
      return kReleaseMode;
    };
  }
}
