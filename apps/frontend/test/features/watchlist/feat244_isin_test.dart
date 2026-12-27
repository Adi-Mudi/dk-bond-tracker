import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/presentation/widgets/isin_hints.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart' show isinInput;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_ledger_test.dart' show fourBonds, openLedger;
import 'feat034_details_test.dart' show dots, hold, isinToType, keys, saved;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

const isin = 'INE000Y05678';
final copy = find.byTooltip('Copy ISIN $isin');

void main() {
  late FakeWatchlist list;
  late List<String> clipboard;
  setUp(() {
    clipboard = [];
    list = fourBonds()..stored = {'b1': saved};
    TestWidgetsFlutterBinding.ensureInitialized();
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, (call) async {
          if (call.method == 'Clipboard.setData') {
            clipboard.add((call.arguments as Map)['text'] as String);
          }
          return null;
        });
  });

  void tall(WidgetTester tester) {
    tester.view.physicalSize = const Size(412 * 3, 2400 * 3);
    addTearDown(tester.view.reset);
  }

  testWidgets('FEAT244 AC1 AC2 TC1 a tap copies the ISIN, the tick stays '
      '3 seconds', (tester) async {
    tall(tester);
    await openLedger(tester, list);
    await tester.tap(copy);
    await tester.pump();
    await tester.pump();
    expect(clipboard, [isin]);
    expect(find.text('ISIN copied: $isin'), findsOne);
    expect(
      find.descendant(of: copy, matching: find.byIcon(Icons.check)),
      findsOne,
    );
    await tester.pump(const Duration(milliseconds: 2900));
    expect(find.text('ISIN copied: $isin'), findsOne);
    await tester.pump(const Duration(milliseconds: 200));
    expect(find.text('ISIN copied: $isin'), findsNothing);
    expect(
      find.descendant(of: copy, matching: find.byIcon(Icons.copy_outlined)),
      findsOne,
    );
  });

  testWidgets('FEAT244 AC1 TC2 one look in the ledger, Details, menu and '
      'Remove', (tester) async {
    Text shown(Finder where) => tester.widget<Text>(
      find.descendant(
        of: find.descendant(of: where, matching: find.byType(IsinTag)).first,
        matching: find.byType(Text),
      ),
    );
    void expectLook(Finder where) {
      final style = shown(where).style!;
      expect(style.color, AppColor.isin);
      expect(style.fontWeight, FontWeight.w700);
    }

    tall(tester);
    await openLedger(tester, list);
    expectLook(find.byType(ListView));
    await tapOn(tester, find.text('Details').first);
    expect(copy, findsOne);
    expectLook(find.byType(SingleChildScrollView));
    await tapOn(tester, dots);
    expectLook(find.byType(BottomSheet));
    expect(
      find.descendant(of: find.byType(BottomSheet), matching: copy),
      findsNothing,
    );
    await tapOn(tester, find.text('Remove from Watchlist'));
    expectLook(find.byType(Dialog));
    expect(
      find.descendant(of: find.byType(Dialog), matching: copy),
      findsNothing,
      reason: 'the ISIN must be typed',
    );
  });

  testWidgets('FEAT244 AC1 TC3 the ISIN in the form has the look too', (
    tester,
  ) async {
    await openLedger(tester, list);
    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
    await tester.enterText(isinInput, 'INE841O07667');
    await tester.pumpAndSettle();
    final style = tester.widget<EditableText>(isinInput).style;
    expect(style.color, AppColor.isin);
    expect(style.fontWeight, FontWeight.w700);
    final hints = tester
        .widgetList<Text>(
          find.descendant(
            of: find.byType(IsinHints),
            matching: find.byType(Text),
          ),
        )
        .where((text) => text.textSpan != null);
    expect(hints, isNotEmpty);
    expect(hints.first.style!.color, AppColor.isin);
  });

  testWidgets('FEAT244 AC3 TC4 a pasted ISIN does not remove', (tester) async {
    await openLedger(tester, list);
    await tapOn(tester, find.text('Details').first);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Remove from Watchlist'));
    await tester.enterText(isinToType, isin);
    await tester.pumpAndSettle();
    expect(find.text('A pasted ISIN is not accepted.'), findsOne);
    expect(
      tester.widget<TextField>(isinToType).controller!.text,
      isEmpty,
      reason: 'nothing of the paste stays',
    );
    expect(hold, findsNothing);
    await keys(tester, 'INE000');
    await tester.enterText(isinToType, 'INE000Y05678');
    await tester.pumpAndSettle();
    expect(find.text('A pasted ISIN is not accepted.'), findsOne);
    await keys(tester, isin);
    await tester.pumpAndSettle();
    expect(find.text('A pasted ISIN is not accepted.'), findsNothing);
    expect(hold, findsOne);
  });

  testWidgets('FEAT244 XC1 TC5 Copy with TalkBack', (tester) async {
    final handle = tester.ensureSemantics();
    tall(tester);
    await openLedger(tester, list);
    expect(
      tester.getSemantics(copy),
      isSemantics(isButton: true, tooltip: 'Copy ISIN $isin'),
    );
    tester.semantics.tap(
      find.semantics.byPredicate((node) => node.tooltip == 'Copy ISIN $isin'),
    );
    await tester.pump();
    await tester.pump();
    expect(clipboard, [isin]);
    expect(
      tester.getSemantics(find.text('ISIN copied: $isin')),
      isSemantics(isLiveRegion: true, label: 'ISIN copied: $isin'),
    );
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await tester.pump(const Duration(seconds: 4));
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT244 XC2 TC6 a card is not higher than before', (
      tester,
    ) async {
      tall(tester);
      await openLedger(tester, list);
      double height(String company) => tester
          .getSize(
            find
                .ancestor(
                  of: find.text(company).last,
                  matching: find.byType(ClipRRect),
                )
                .first,
          )
          .height;
      // Measured on the page before FE-D-35, with the same fonts.
      expect(height('Example Power Limited'), lessThanOrEqualTo(241));
      expect(height('Example Finance Limited'), lessThanOrEqualTo(402));
    });
  });
}
