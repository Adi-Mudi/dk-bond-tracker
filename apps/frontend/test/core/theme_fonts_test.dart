import 'package:app/core/theme/app_theme.dart';
import 'package:app/main.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  double width(TextStyle style) => (TextPainter(
    text: TextSpan(text: 'DK Bond Alert ₹ 1,00,000', style: style),
    textDirection: TextDirection.ltr,
  )..layout()).width;

  test('the bundled fonts load and bold text is really bold', () async {
    for (final (family, file) in [
      (AppText.body.fontFamily!, 'Inter'),
      (AppText.codeFont, 'JetBrainsMono'),
    ]) {
      final font = FontLoader(family)
        ..addFont(rootBundle.load('assets/fonts/$file.ttf'));
      await font.load();
    }
    final normal = width(AppText.body);
    expect(normal, isNot(width(const TextStyle(fontSize: 14))));
    expect(
      width(AppText.body.copyWith(fontWeight: FontWeight.w700)),
      greaterThan(normal),
    );
  });

  test('the font licences are shown in the app', () async {
    final entries = await fontLicences().toList();
    expect(entries.expand((e) => e.packages), ['Inter', 'JetBrainsMono']);
    for (final e in entries) {
      expect(
        e.paragraphs.map((p) => p.text).join(' '),
        contains('SIL OPEN FONT LICENSE'),
      );
    }
  });
}
