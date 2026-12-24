@Tags(['feat009'])
library;

import 'dart:async';

import 'package:app/core/network/connection.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/copy_text.dart';
import 'package:app/core/widgets/focus_ring.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        appError,
        clear,
        fetch,
        fetchIsin,
        found,
        foundLabel,
        isinField,
        noAnswer,
        noInternet,
        ok,
        openAddForm,
        problem,
        retry;

const channel = MethodChannel('dkbt/phone');

bool _isFrame(Symbol method, List<dynamic> given) =>
    method == #drawRRect && (given[1] as Paint).strokeWidth == 3;

Finder get ring => find.descendant(
  of: find.byType(FocusRing),
  matching: find.byType(CustomPaint),
);

void main() {
  late FakeEngine engine;

  setUp(() => engine = FakeEngine((_) async => ok(answer(found))));

  testWidgets('FEAT009 XC23 TC95 without internet the engine is not asked', (
    tester,
  ) async {
    await openAddForm(tester, engine, connected: () async => false);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text('Offline'), findsOne);
    expect(find.text(noInternet), findsOne);
    expect(engine.lookups, 0);
  });

  for (final (tc, reply, label, message) in [
    ('502', () => problem(502, 'fetchFailed'), 'No answer', noAnswer),
    ('500', () => problem(500, 'internalError'), 'App error', appError),
    ('bad JSON', () => http.Response('{', 200), 'App error', appError),
    (
      'no engine',
      () => throw http.ClientException('gone'),
      'App error',
      appError,
    ),
  ]) {
    testWidgets('FEAT009 XC23 TC96 $tc shows "$label"', (tester) async {
      engine.reply = (_) async => reply();
      await openAddForm(tester, engine);
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      expect(find.text(label), findsOne);
      expect(find.text(message), findsOne);
      await tester.enterText(isinField, 'INE0');
      await tester.pump();
      expect(find.text(label), findsNothing);
      expect(find.text(message), findsNothing);
    });
  }

  testWidgets('FEAT009 XC23 TC97 no error for an ISIN that was changed', (
    tester,
  ) async {
    final gate = Completer<http.Response>();
    engine.reply = (_) => gate.future;
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.enterText(isinField, 'INE0');
    gate.complete(problem(502, 'fetchFailed'));
    await tester.pumpAndSettle();
    expect(find.text('No answer'), findsNothing);
    expect(retry, findsNothing);
  });

  testWidgets('FEAT009 XC23 TC98 the phone tells whether it is connected', (
    tester,
  ) async {
    final phone = tester.binding.defaultBinaryMessenger;
    addTearDown(() => phone.setMockMethodCallHandler(channel, null));
    for (final said in [true, false]) {
      phone.setMockMethodCallHandler(channel, (_) async => said);
      expect(await phoneIsConnected(), said);
    }
    phone.setMockMethodCallHandler(channel, (_) async => null);
    expect(await phoneIsConnected(), isTrue);
    phone.setMockMethodCallHandler(
      channel,
      (_) => throw PlatformException(code: 'none'),
    );
    final container = ProviderContainer.test();
    expect(await container.read(connectedProvider)(), isTrue);
  });

  testWidgets('FEAT009 XC23 TC106 a change of network does not stop Fetch', (
    tester,
  ) async {
    var asked = 0;
    await openAddForm(tester, engine, connected: () async => asked++ > 0);
    await fetchIsin(tester, found);
    await tester.pump(const Duration(seconds: 1));
    await tester.pumpAndSettle();
    expect(find.text(foundLabel), findsOne);
    expect(engine.lookups, 1);
  });

  testWidgets('FEAT009 XC24 TC99 menu and plus hide while typing', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await openAddForm(tester, engine);
    await tester.showKeyboard(isinField);
    tester.view.viewInsets = const FakeViewPadding(bottom: 260);
    await tester.pumpAndSettle();
    expect(find.byType(FloatingActionButton), findsNothing);
    expect(find.text('Dashboard'), findsNothing);
    expect(
      tester.widget<EditableText>(find.byType(EditableText)).focusNode.hasFocus,
      isTrue,
    );
    tester.view.viewInsets = FakeViewPadding.zero;
    await tester.pumpAndSettle();
    expect(find.byType(FloatingActionButton), findsOne);
    expect(find.text('Dashboard'), findsOne);
  });

  testWidgets('FEAT009 XC25 TC100 the selected control has a dark frame', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, found);
    await tester.pumpAndSettle();
    expect(ring.first, isNot(paints..something(_isFrame)));
    for (final control in [clear, fetch]) {
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pumpAndSettle();
      final at = tester.getCenter(control);
      expect(
        ring.first,
        paints..something(
          (method, given) =>
              _isFrame(method, given) &&
              (given[0] as RRect).center == at &&
              (given[1] as Paint).color.toARGB32() == AppColor.ink.toARGB32(),
        ),
      );
    }
    await tester.tapAt(const Offset(5, 300));
    await tester.pumpAndSettle();
    expect(ring.first, isNot(paints..something(_isFrame)));
  });

  testWidgets('FEAT009 XC25 TC107 the frame never covers the tabs', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await openAddForm(tester, engine);
    await tester.enterText(isinField, found);
    await tester.pumpAndSettle();
    for (var i = 0; i < 2; i++) {
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pumpAndSettle();
    }
    final page = Scrollable.of(tester.element(fetch));
    final top = tester.getRect(find.byWidget(page.widget)).top;
    final button = tester.getRect(fetch);
    page.position.jumpTo(page.position.pixels + button.center.dy - top);
    await tester.pumpAndSettle();
    expect(tester.getRect(fetch).top, lessThan(top));
    expect(
      ring.first,
      paints..something(
        (method, given) =>
            _isFrame(method, given) && (given[0] as RRect).top >= top - 3,
      ),
    );
    page.position.jumpTo(page.position.pixels + button.height);
    await tester.pumpAndSettle();
    expect(ring.first, isNot(paints..something(_isFrame)));
  });

  testWidgets('FEAT009 XC26 TC101 a fact is copied, never shared', (
    tester,
  ) async {
    String? copied;
    final phone = tester.binding.defaultBinaryMessenger
      ..setMockMethodCallHandler(SystemChannels.platform, (call) async {
        if (call.method == 'Clipboard.setData') {
          copied = (call.arguments as Map)['text'] as String;
        }
        return null;
      });
    addTearDown(
      () => phone.setMockMethodCallHandler(SystemChannels.platform, null),
    );
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    final name = find.widgetWithText(CopyText, '30 Sep 2028');
    await tester.ensureVisible(name);
    await tester.pumpAndSettle();
    await tester.longPress(name);
    await tester.pumpAndSettle();
    expect(find.text('Share'), findsNothing);
    await tester.tap(find.text('Select all'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Copy'));
    await tester.pumpAndSettle();
    expect(copied, '30 Sep 2028');
  });

  testWidgets('FEAT009 XC27 TC102 the More sheet has a Close button', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.tap(find.text('More'));
    await tester.pumpAndSettle();
    expect(find.text('Settings'), findsOne);
    await tester.tap(find.byTooltip('Close'));
    await tester.pumpAndSettle();
    expect(find.text('Settings'), findsNothing);
  });

  testWidgets('FEAT009 XC28 TC103 the ledger says that it comes later', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.tap(find.text('LEDGER'));
    await tester.pumpAndSettle();
    expect(find.text('COMING SOON'), findsOne);
    expect(find.text('Your watched bonds will appear here.'), findsOne);
  });

  testWidgets('FEAT009 XC29 TC104 the locked ISIN has the clear signs', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text(foundLabel), findsOne);
    final locked = tester.widget<CopyText>(
      find.descendant(of: find.byType(Chip), matching: find.byType(CopyText)),
    );
    expect(locked.style.fontFeatures, clearSigns);
  });

  testWidgets('FEAT009 XC29 TC108 the ISIN is read before its note', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byType(Chip));
    await tester.pumpAndSettle();
    final read = tester.semantics
        .simulatedAccessibilityTraversal()
        .map((node) => node.label)
        .toList();
    final isin = read.indexWhere((label) => label.contains(found));
    final note = read.indexWhere((l) => l.contains('Cannot be changed'));
    expect(isin, greaterThanOrEqualTo(0));
    expect(note, greaterThan(isin));
    handle.dispose();
  });

  for (final width in [360.0, 412.0, 800.0, 1280.0]) {
    testWidgets('FEAT009 XC30 TC105 the top bar fills $width dp', (
      tester,
    ) async {
      tester.view.physicalSize = Size(width, 800);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      await openAddForm(tester, engine);
      expect(tester.getRect(find.byType(CircleAvatar)).right, width - 16);
      expect(tester.getRect(find.text('DK Bond Alert')).left, 16);
      expect(tester.takeException(), isNull);
    });
  }
}
