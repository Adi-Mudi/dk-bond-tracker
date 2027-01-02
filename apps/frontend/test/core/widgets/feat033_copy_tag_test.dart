import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/page_look.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

const company = 'Example Finance Limited';
const isin = 'INE000X01234';

/// The clipboard of the phone; null refuses.
List<String> watchCopies(WidgetTester tester, {bool refuses = false}) {
  final copies = <String>[];
  final phone = tester.binding.defaultBinaryMessenger;
  phone.setMockMethodCallHandler(SystemChannels.platform, (call) async {
    if (call.method != 'Clipboard.setData') return null;
    if (refuses) throw PlatformException(code: 'none');
    copies.add((call.arguments as Map)['text'] as String);
    return null;
  });
  addTearDown(
    () => phone.setMockMethodCallHandler(SystemChannels.platform, null),
  );
  return copies;
}

/// A card that opens at a tap, with both signs in it.
Future<List<String>> showCard(
  WidgetTester tester, {
  double width = 412,
  double letters = 1,
  bool isDim = false,
}) async {
  tester.view
    ..devicePixelRatio = 1
    ..physicalSize = Size(width, 600);
  addTearDown(tester.view.reset);
  final opened = <String>[];
  await tester.pumpWidget(
    StateScope(
      child: MaterialApp(
        theme: appTheme,
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: MediaQuery(
          data: MediaQueryData(textScaler: TextScaler.linear(letters)),
          child: Scaffold(
            body: Align(
              alignment: Alignment.topLeft,
              child: InkWell(
                onTap: () => opened.add('card'),
                child: OverhangHost(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      CopyTag.company(company, isin, isDim: isDim),
                      CopyTag.isin(isin, isDim: isDim),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    ),
  );
  return opened;
}

Toast? toast(WidgetTester tester) =>
    StateScope.containerOf(tester.element(find.byType(OverhangHost)))
        .read(toastProvider);

Future<void> tapSign(WidgetTester tester, String name) async {
  await tester.tap(find.byTooltip(name));
  await tester.pump();
}

Color boxOf(WidgetTester tester, String text) {
  final box = find.ancestor(
    of: find.text(text),
    matching: find.byType(DecoratedBox),
  );
  return (tester.widget<DecoratedBox>(box.first).decoration as BoxDecoration)
      .color!;
}

void main() {
  testWidgets(
    'FEAT033 TC72 the sign copies company name and ISIN, and the card stays closed',
    (tester) async {
      final copies = watchCopies(tester);
      final opened = await showCard(tester);
      await tapSign(tester, 'Copy company name and ISIN');
      expect(copies, ['$company $isin']);
      expect(toast(tester)?.text, 'Company name and ISIN copied');
      await tapSign(tester, 'Copy ISIN');
      expect(copies.last, isin);
      expect(toast(tester)?.text, 'ISIN copied');
      expect(opened, isEmpty);
      await tester.pump(ToastController.time);
    },
  );

  testWidgets('FEAT033 TC72 a tap beside the sign opens the card', (
    tester,
  ) async {
    final opened = await showCard(tester);
    await tester.tap(find.text(company));
    expect(opened, ['card']);
  });

  testWidgets('FEAT033 TC72 a phone that does not copy is told', (
    tester,
  ) async {
    final copies = watchCopies(tester, refuses: true);
    await showCard(tester);
    await tapSign(tester, 'Copy company name and ISIN');
    expect(copies, isEmpty);
    expect(toast(tester)?.text, 'Could not copy. Please try again.');
    await tester.pump(ToastController.time);
  });

  for (final width in [320.0, 412.0]) {
    for (final letters in [1.0, 2.0]) {
      testWidgets(
        'FEAT033 TC79 the signs are 48 dp and readable at $width dp, letters × $letters',
        (tester) async {
          for (final isDim in [false, true]) {
            await showCard(
              tester,
              width: width,
              letters: letters,
              isDim: isDim,
            );
            expect(tester.takeException(), isNull);
            for (final name in ['Copy company name and ISIN', 'Copy ISIN']) {
              final sign = tester.getSize(
                find.ancestor(
                  of: find.byTooltip(name),
                  matching: find.byType(IconButton),
                ),
              );
              expect(sign, const Size(48, 48));
            }
            await expectLater(tester, meetsGuideline(textContrastGuideline));
          }
        },
      );
    }
  }

  testWidgets('FEAT033 TC75 the boxes of a bond that is over are grey', (
    tester,
  ) async {
    await showCard(tester);
    expect(boxOf(tester, company), AppColor.isinSoft);
    await showCard(tester, isDim: true);
    expect(boxOf(tester, company), dimTag);
    expect(boxOf(tester, isin), dimTag);
  });
}
