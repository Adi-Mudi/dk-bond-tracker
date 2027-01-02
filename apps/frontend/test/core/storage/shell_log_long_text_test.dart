// traces: FEAT-033
// The mask of the app log with the cases of Portfolio and Goals. The mask itself
// and its own tests (shell_log_test.dart) come from FEAT-236.
import 'package:app/core/storage/shell_log.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('PG-19 a text of 200,000 letters is masked at once', () {
    final long = 'x' * 200000;
    for (final text in [long, '$long me@home.in', 'me@home.in $long']) {
      final clock = Stopwatch()..start();
      final message = ShellLog.maskMessage(text);
      final trace = ShellLog.maskTrace(text);
      expect(clock.elapsed, lessThan(const Duration(seconds: 2)));
      expect(message.length, lessThanOrEqualTo(500));
      expect(message + trace, isNot(contains('home.in')));
    }
  });

  test('PG-19 a name of more than 64 letters leaves nothing in the log', () {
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

  test('PG-19 beside a long text the other private values go too', () {
    final long = 'n' * 100;
    expect(
      ShellLog.maskTrace(
        '$long-INE002A08427-$long ya29.$long 1//$long 1//$long.a@home.in',
      ),
      // The key goes as a whole, also its first signs (FEAT-236).
      '$long-***-$long *** *** ***',
    );
  });

  test('PG-22 the work grows only with the length of the text', () {
    // Five times the text of PG-19 in the same 2 seconds.
    for (final text in ['x' * 1000000, 'a.' * 500000, 'a@${'x' * 1000000}']) {
      final clock = Stopwatch()..start();
      ShellLog.maskMessage(text);
      ShellLog.maskTrace(text);
      expect(clock.elapsed, lessThan(const Duration(seconds: 2)));
    }
  });

  test(
    'PG-22 a private ISIN stays hidden when a key or a number touches it',
    () {
      for (final (text, stays) in [
        ('INE0A0A0A0B7ya29.abc', '******'),
        ('INE0A0A0A0B71//abc', '******'),
        ('12INE0A0A0A0B7', '#***'),
      ]) {
        expect(ShellLog.maskMessage(text), stays);
      }
    },
  );
}
