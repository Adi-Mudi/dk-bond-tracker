import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/sync_pill.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> show(
  WidgetTester tester, {
  FrameState state = const FrameState(lastFetched: '2h ago', unreadAlerts: 2),
  Size size = const Size(412, 844),
  double text = 1,
  bool still = false,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    MaterialApp(
      theme: appTheme,
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(
          textScaler: TextScaler.linear(text),
          disableAnimations: still,
        ),
        child: child!,
      ),
      home: AppFrame(
        state: state,
        selected: 0,
        onSelect: (_) {},
        onToggleAmounts: () {},
        onAlerts: () {},
        onSync: () {},
        onAdd: () {},
        child: const SizedBox.expand(),
      ),
    ),
  );
  await tester.pump();
}

void main() {
  testWidgets('places and sizes are those of the locked design', (
    tester,
  ) async {
    await show(tester);
    final order = [
      find.text('DK Bond Alert'),
      find.byType(SyncPill),
      find.byTooltip('Show amounts'),
      find.byTooltip('Alerts, 2 new'),
      find.byType(CircleAvatar),
    ].map((f) => tester.getCenter(f).dx).toList();
    expect(order, [...order]..sort());
    expect(find.text('2'), findsOneWidget);
    final add = tester.getRect(find.byType(FloatingActionButton));
    expect(add.size, const Size(56, 56));
    expect((412 - add.right, 844 - add.bottom), (16, 104));
    expect(tester.getTopLeft(find.text('Dashboard')).dy, greaterThan(844 - 56));
    for (final gone in [Drawer, TextField, TabBar, AppBar]) {
      expect(find.byType(gone), findsNothing);
    }
  });

  testWidgets('touch areas, names and contrast are good enough', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    for (final sync in SyncStatus.values) {
      await show(
        tester,
        state: FrameState(sync: sync, lastFetched: '2h ago'),
        still: true,
      );
      await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
      await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
      await expectLater(tester, meetsGuideline(textContrastGuideline));
    }
    handle.dispose();
  });

  testWidgets('nothing is cut off on a small phone with large text', (
    tester,
  ) async {
    for (final sync in SyncStatus.values) {
      await show(
        tester,
        state: FrameState(sync: sync, unreadAlerts: 120),
        size: const Size(320, 568),
        text: 2,
        still: true,
      );
      expect(tester.takeException(), isNull);
    }
  });

  testWidgets('sync turns while it runs and is red after a failure', (
    tester,
  ) async {
    Icon icon() => tester.widget<Icon>(
      find.descendant(of: find.byType(SyncPill), matching: find.byType(Icon)),
    );
    await show(tester, state: const FrameState());
    expect(find.text('Never synced'), findsOneWidget);
    expect(icon().color, AppColor.accent);
    await show(tester, state: const FrameState(sync: SyncStatus.running));
    expect(find.text('Syncing…'), findsOneWidget);
    expect(tester.hasRunningAnimations, isTrue);
    await show(
      tester,
      state: const FrameState(sync: SyncStatus.running),
      still: true,
    );
    expect(tester.hasRunningAnimations, isFalse);
    await show(
      tester,
      state: const FrameState(
        sync: SyncStatus.failed,
        lastFetched: 'yesterday',
      ),
    );
    expect(icon().color, AppColor.error);
    final dot = find.descendant(
      of: find.byType(SyncPill),
      matching: find.byType(Badge),
    );
    expect(tester.widget<Badge>(dot).isLabelVisible, isTrue);
    expect(find.text('yesterday'), findsOneWidget);
    expect(find.bySemanticsLabel('Sync failed, yesterday'), findsOneWidget);
  });
}
