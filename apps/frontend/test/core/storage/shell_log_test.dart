import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:app/core/storage/shell_log.dart';
import 'package:app/main.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late Directory data;
  late DateTime now;
  late ShellLog log;
  File file() => File('${data.path}/logs/shell.jsonl');
  List<Map<String, dynamic>> lines() => [
    for (final line in file().readAsLinesSync())
      jsonDecode(line) as Map<String, dynamic>,
  ];

  setUp(() {
    data = Directory.systemTemp.createTempSync('shell_log');
    now = DateTime.utc(2026, 12, 21, 10);
    log = ShellLog(clock: () => now);
  });
  tearDown(() => data.deleteSync(recursive: true));

  test('lines from before the opening are kept', () {
    log.event('INFO', 'shell_started', {'androidSdk': 36});
    log.open(data);
    log.event('INFO', 'engine_ready', {'engineReadyMs': 900});
    expect(lines().map((l) => l['event']), ['shell_started', 'engine_ready']);
    expect(lines().first, {
      'ts': '2026-12-21T10:00:00.000Z',
      'level': 'INFO',
      'severityNumber': 9,
      'event': 'shell_started',
      'service': 'shell',
      'logSchema': 1,
      'startedAt': '2026-12-21T10:00:00.000Z',
      'androidSdk': 36,
    });
  });

  test('an error has no private value and carries the last ten pages', () {
    log.open(data);
    for (var i = 0; i < 12; i++) {
      log.route('/page$i');
    }
    log.error(
      'platform_error',
      const FormatException(
        'bad INE002A08427 of me@home.in ya29.abc 1,25,000.50',
      ),
      StackTrace.fromString(
        '#0      Goal.save (package:app/features/goals/goal.dart:12:3)\n'
        '#1      main (package:app/main.dart:4:1)\n'
        '#2      INE002A08427 me@home.in ya29.abc 1//key (package:x/y.dart:1:1)',
      ),
    );
    final line = lines().last;
    expect(line['stack'], contains('#2      *** *** *** *** (package:x/y'));
    expect(line['message'], 'FormatException: bad *** of *** *** #');
    expect((line['breadcrumbs'] as List).first, '/page2');
    expect(line['breadcrumbs'], hasLength(10));
    expect(line['fingerprint'], matches(RegExp(r'^[0-9a-f]{12}$')));
  });

  group('FEAT-236 XC-11 the mask', () {
    int quicker(int best, List<String> texts) {
      final clock = Stopwatch()..start();
      for (final text in texts) {
        ShellLog.maskMessage(text);
        ShellLog.maskTrace(text);
      }
      return math.min(best, clock.elapsedMicroseconds);
    }

    // The time of one text of 20,000 letters, in times of the same letters in
    // sixteen short texts: about 1 when each letter is read once. The two are
    // measured in turns, the best of many each. A busy computer can still slow
    // the long text more than the short ones: up to 5.6 was seen with the good
    // mask, and 8.1 to 16.9 with three slow ones. So the limit is 8.
    double timesTheWork(String part, String end) {
      final short = part * (1250 ~/ part.length);
      const second = Duration.microsecondsPerSecond;
      var (whole, pieces) = (60 * second, 60 * second);
      for (var i = 0; i < 15; i++) {
        whole = quicker(whole, ['${short * 16}$end']);
        pieces = quicker(pieces, List.filled(16, '$short$end'));
        // A mask that reads letters again: one run says enough.
        if (whole > second) break;
      }
      return whole / pieces;
    }

    test('TC-57 four times the text takes about four times as long', () {
      // Measured with sixteen times the text, so that a slow mask stands out
      // more: the old one is about sixteen times too slow.
      for (final part in [
        'x',
        '@',
        '.',
        '-',
        '1,',
        'é',
        'a.',
        'a@',
        'a@b.c-',
        'a@b.c-d.',
        'ya29.x.',
        '1//',
      ]) {
        for (final end in ['', ' me@home.in']) {
          expect(timesTheWork(part, end), lessThan(8), reason: part);
        }
      }
    });

    test('TC-57 a text of 200,000 letters is masked at once', () {
      // The shorter text comes first, with its part of the 5 seconds: a mask
      // that reads letters again is red there and does not hold the run.
      for (final (sign, letters) in [
        for (final letters in [20000, 200000])
          for (final sign in ['x', '@', '.', '-']) (sign, letters),
      ]) {
        final long = sign * letters;
        final clock = Stopwatch()..start();
        final told = [
          for (final text in ['$long me@home.in', 'me@home.in $long']) ...[
            ShellLog.maskMessage(text),
            ShellLog.maskTrace(text),
          ],
        ];
        expect(
          clock.elapsed,
          lessThan(const Duration(seconds: 5) * (letters / 200000)),
        );
        expect(told.join(), isNot(contains('home.in')));
      }
    });

    test('TC-58 a mail name of any length leaves nothing in the log', () {
      for (final length in [1, 63, 64, 65, 66, 128, 129, 400]) {
        final name = 'first.last+${'n' * length}';
        for (final (text, stays) in [
          ('of $name@home.in now', 'of *** now'),
          ('of me@home.in,$name@home.in now', 'of ***,*** now'),
          ('of me@home.in-$name@home.in now', 'of ****** now'),
          // No address: nothing is private, so the text stays.
          ('of $name now', 'of $name now'),
          ('of $name@ now', 'of $name@ now'),
        ]) {
          expect(ShellLog.maskTrace(text), stays);
          expect(ShellLog.maskMessage(text), stays);
        }
      }
    });

    test('TC-59 an ISIN stays hidden when a key or a number touches it', () {
      for (final (text, stays) in [
        ('INE0A0A0A0B7ya29.abc', '******'),
        ('INE0A0A0A0B71//abc', '******'),
        ('12INE0A0A0A0B7', '#***'),
        ('ya29.key1,1 and 1//key1,1', '***# and ***#'),
      ]) {
        expect(ShellLog.maskMessage(text), stays);
      }
    });

    test('TC-62 a text is hidden first and cut afterwards', () {
      // Cut first, the half of an address at the limit is no address any more
      // and stays.
      for (final (mask, limit) in [
        (ShellLog.maskMessage, 500),
        (ShellLog.maskTrace, 8000),
      ]) {
        for (final private in [
          'owner@home.in',
          'INE0A0A0A0B7',
          'ya29.key.key',
          '1//keykey',
        ]) {
          final before = '${'x' * (limit - 7)} ';
          expect(mask('$before$private'), '$before***');
          expect(mask('$before$private and more'), '$before*** an');
        }
      }
      // Only the second look sees this one. Cut between the two looks, its
      // half stays.
      final before = '${'x' * 493} ';
      expect(ShellLog.maskMessage('${before}12XSA1B2C3D4E6'), '$before#***');
    });

    test('TC-61 everything that was hidden stays hidden', () {
      // The masks of release 3.5.1, over every row of up to three parts.
      final masks = RegExp(
        r'\b[A-Z]{2}[A-Z0-9]{9}[0-9]\b|[\w.+-]+@[\w-]+\.[\w.]+|ya29\.[\w-]+|1//[\w-]+',
      );
      final numbers = RegExp(r'\d[\d,.]*\d');
      String before(String text) => text.replaceAll(masks, '***');
      final signs = RegExp('[*#]');
      bool within(String now, String old) {
        final rest = old.replaceAll(signs, '').split('').iterator;
        return now.replaceAll(signs, '').split('').every((sign) {
          while (rest.moveNext()) {
            if (rest.current == sign) return true;
          }
          return false;
        });
      }

      const parts = [
        ...['', 'a', '1', '.', '-', '@', ' ', '/', 'home.in', '@home.in'],
        ...['1//', '1//key', 'ya29.', 'ya29.key', 'INE0A0A0A0B7'],
        ...['B', '0', '_', ',', '+', 'x1', 'é'],
      ];
      for (final a in parts) {
        for (final b in parts) {
          for (final c in parts) {
            for (final text in ['$a$b$c', '1//key$a$b$c']) {
              final old = before(text);
              expect(within(ShellLog.maskTrace(text), old), isTrue);
              final told = before(old.replaceAll(numbers, '#'));
              expect(within(ShellLog.maskMessage(text), told), isTrue);
            }
          }
        }
      }
    });

    test('TC-60 the app hides what the engine hides', () {
      // The same list stands in test_feat237_log_mask.py.
      for (final (text, stays) in [
        ('of INE0A0A0A0B7, paid', 'of ***, paid'),
        ('to me@home.in now', 'to *** now'),
        ('to first.last+tag@my-home.co.in now', 'to *** now'),
        ('me@home.in,you@home.in', '***,***'),
        ('token=ya29.abc-D_1 and 1//0abc-D_1', 'token=*** and ***'),
        ('INE0A0A0A0B7 me@home.in ya29.abc 1//abc', '*** *** *** ***'),
        ('an @ and a name@ and a 1/2', 'an @ and a name@ and a 1/2'),
        // An address beside a key: no half of either stays.
        ('1//key@home.in', '***'),
        ('1//key@home.in1//key', '***'),
        ('me@home.in1//key', '***'),
        ('INE0A0A0A0B7@home.in1//key', '***'),
        ('1//key.me@home.in ya29.key@home.in', '*** ***'),
        // The whole domain, also after a "-" and in a hanging address.
        ('to owner@mail.my-company.com now', 'to *** now'),
        ('to owner@a.b-c.co-op.in,me@x-y.my--z.in now', 'to ***,*** now'),
        ('to owner@mail.in-@mail.in now', 'to *** now'),
        // An ISIN that touches a number, a word, a key or another ISIN.
        ('12INE0A0A0A0B7', '12***'),
        ('of INE0A0A0A0B7/34 and INE0A0A0A0B7.5', 'of ***/34 and ***.5'),
        ('INE0A0A0A0B7INE0A0A0A0B7', '******'),
        ('INE0A0A0A0B7ya29.abc', '******'),
        ('file INE0A0A0A0B7_old.csv', 'file ***_old.csv'),
        // Two keys without a space.
        ('1//abc1//def ya29.abcya29.def 1//abcya29.def', '*** *** ***'),
        // Letters of every language, also a letter with its mark apart, and a
        // "'" in a name.
        ('to jörg@home.in and jo\u0308rg@home.in now', 'to *** and *** now'),
        ('to me@höme.in and ज@home.in१२ now', 'to *** and *** now'),
        ('ya29.é1 1//é1 éINE0A0A0A0B7é', '*** *** é***é'),
        ("to o'brien@home.in now", 'to *** now'),
        ('éXS0A1B2C3D45', 'é***'),
        // A key with more than one dot.
        ('token=ya29.a.b and ya29.a.b-c.D_1, done', 'token=*** and ***, done'),
        ('ya29.a.b1//c.d', '***.d'),
        ('of US0378331005 now', 'of *** now'),
        // Our own ids and error texts stay as they are.
        ('job 01JFDKBTSRC000000000000001', 'job 01JFDKBTSRC000000000000001'),
        (
          'UNIQUE constraint failed: bond_position.id',
          'UNIQUE constraint failed: bond_position.id',
        ),
        (
          'GET /api/v1/bonds of api.bondcentral.in: TLSV1_ALERT',
          'GET /api/v1/bonds of api.bondcentral.in: TLSV1_ALERT',
        ),
      ]) {
        expect(ShellLog.maskTrace(text), stays);
      }
      // SAME_ERRORS there: an error text loses its numbers too.
      for (final (text, stays) in [
        ('12INE0A0A0A0B7', '#***'),
        ('INE0A0A0A0B7345', '***#'),
        ('INE0A0A0A0B7.50 and 1,00,000.50INE0A0A0A0B7', '***# and #***'),
        ('ya29.key1,1 and 1//key1,1', '***# and ***#'),
        ('12XSA1B2C3D4E6', '#***'),
        ('11//key 1//key9 3.1//é', '#*** *** #***'),
        ('paid १२३ of 7', 'paid # of 7'),
        ('no such column: units at line 3', 'no such column: units at line 3'),
      ]) {
        expect(ShellLog.maskMessage(text), stays);
      }
    });
  });

  test('the mark of a fault does not depend on the line number', () {
    String mark(String place) => ShellLog.fingerprint(
      'StateError',
      StackTrace.fromString('#0      a (package:app/$place)'),
    );
    expect(mark('a.dart:1:2'), mark('a.dart:9:9'));
    expect(mark('a.dart:1:2'), isNot(mark('b.dart:1:2')));
  });

  test('more than 100 lines a minute are counted, not written', () {
    log.open(data);
    for (var i = 0; i < 130; i++) {
      log.event('WARNING', 'api_call_failed');
    }
    expect(lines(), hasLength(100));
    now = now.add(const Duration(minutes: 1));
    log.event('INFO', 'engine_ready');
    expect(lines(), hasLength(102));
    expect(lines()[100]['count'], 30);
  });

  test('lines older than 7 days go, and a damaged line does no harm', () {
    log
      ..open(data)
      ..event('INFO', 'shell_started');
    now = now.add(const Duration(days: 5));
    log.event('INFO', 'engine_ready');
    file().writeAsBytesSync([0xff, 0x7b, 10], mode: FileMode.append);
    now = now.add(const Duration(days: 3));
    ShellLog(clock: () => now).open(data);
    expect(lines().map((l) => l['event']), ['engine_ready']);
  });

  test('the file stays under 1 MB and keeps the newest lines', () {
    log.open(data);
    file().writeAsStringSync('{"old":"${'x' * 990}"}\n' * 998);
    log.event('INFO', 'engine_ready', {'x': 'y' * 2000});
    expect(file().lengthSync(), lessThan(ShellLog.maxBytes));
    expect(file().lengthSync(), greaterThan(400000));
    expect(lines().last['event'], 'engine_ready');
  });

  test('a storage that cannot be written does not disturb the app', () {
    File('${data.path}/logs').writeAsStringSync('');
    log
      ..open(data)
      ..event('INFO', 'engine_ready');
  });

  test('uncaught errors are written', () {
    final before = FlutterError.onError;
    final dispatcher = PlatformDispatcher.instance.onError;
    log
      ..open(data)
      ..catchErrors();
    final print = FlutterError.presentError;
    FlutterError.presentError = (_) {};
    FlutterError.onError!(FlutterErrorDetails(exception: StateError('a')));
    PlatformDispatcher.instance.onError!(StateError('b'), StackTrace.empty);
    FlutterError.presentError = print;
    FlutterError.onError = before;
    PlatformDispatcher.instance.onError = dispatcher;
    expect(lines().map((l) => l['event']), ['flutter_error', 'platform_error']);
  });

  testWidgets('the start tells the phone and how the last run ended', (
    tester,
  ) async {
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('dkbt/phone'),
      (_) async => {
        'startKind': 'cold',
        'androidSdk': 36,
        'exit': {
          'reason': 'crash',
          'time': 0,
          'description': 'amount 1,000',
          'trace': null,
        },
      },
    );
    await logStart(log);
    log.open(data);
    expect(lines().map((l) => l['event']), ['shell_started', 'previous_exit']);
    expect(lines().first.containsKey('exit'), isFalse);
    expect(lines().last['description'], 'amount #');
    expect(lines().last['exitTime'], '1970-01-01T00:00:00.000Z');
  });

  testWidgets('FEAT-236 XC-11 TC-63 the trace of a hanging app is masked', (
    tester,
  ) async {
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('dkbt/phone'),
      (_) async => {
        'exit': {
          'reason': 'anr',
          'time': 0,
          'description': 'no answer to me@home.in',
          'trace': 'main: INE0A0A0A0B7 me@home.in ya29.key 1//key\n  at wait',
        },
      },
    );
    await logStart(log);
    log.open(data);
    expect(lines().last['description'], 'no answer to ***');
    expect(lines().last['trace'], 'main: *** *** *** ***\n  at wait');
  });
}
