import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/glass_title.dart';
import 'package:app/core/widgets/sync_button.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> show(
  WidgetTester tester, {
  FrameState state = const FrameState(
    sinceSync: Duration(minutes: 20),
    unreadAlerts: 2,
  ),
  Size size = const Size(412, 844),
  double text = 1,
  bool still = false,
  VoidCallback? onSync,
  VoidCallback? onSearch,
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
        onSearch: onSearch ?? () {},
        onSync: onSync,
        onAdd: () {},
        child: const SizedBox.expand(),
      ),
    ),
  );
  await tester.pump();
}

void main() {
  testWidgets(
    'FEAT-001 TC-1 TC-2: places and sizes are those of the locked design',
    (tester) async {
      await show(tester);
      final order = [
        find.byType(GlassTitle),
        find.byTooltip('Search'),
        find.byType(SyncButton),
        find.byTooltip('Show amounts'),
        find.byTooltip('Alerts, 2 new'),
      ].map((f) => tester.getCenter(f).dx).toList();
      expect(order, [...order]..sort());
      expect(find.text('2'), findsOneWidget);
      expect(find.byTooltip('Search'), findsOneWidget);
      final add = tester.getRect(find.byType(FloatingActionButton));
      expect(add.size, const Size(56, 56));
      expect((412 - add.right, 844 - add.bottom), (16, 104));
      expect(
        tester.getTopLeft(find.text('Dashboard')).dy,
        greaterThan(844 - 56),
      );
      for (final gone in [Drawer, TextField, TabBar, AppBar]) {
        expect(find.byType(gone), findsNothing);
      }
    },
  );

  testWidgets(
    'FEAT-001 TC-25 a: touch areas, names and contrast are good enough',
    (tester) async {
      final handle = tester.ensureSemantics();
      for (final sync in SyncStatus.values) {
        await show(
          tester,
          state: FrameState(sync: sync, sinceSync: const Duration(hours: 2)),
          still: true,
        );
        await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
        await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
        await expectLater(tester, meetsGuideline(textContrastGuideline));
      }
      handle.dispose();
    },
  );

  testWidgets('FEAT-001 TC-25 b: the sync icon stands out in every state', (
    tester,
  ) async {
    for (final sync in SyncStatus.values) {
      for (final hours in [null, 1, 2, 12, 48]) {
        final since = hours == null ? null : Duration(hours: hours);
        await show(
          tester,
          state: FrameState(sync: sync, sinceSync: since),
          still: true,
        );
        final icon = tester.widget<IconButton>(
          find.descendant(
            of: find.byType(SyncButton),
            matching: find.byType(IconButton),
          ),
        );
        final color = Color.alphaBlend(icon.color!, AppColor.surface);
        final contrast = 1.05 / (color.computeLuminance() + 0.05);
        expect(contrast, greaterThanOrEqualTo(3), reason: '$sync $hours');
      }
    }
  });

  testWidgets(
    'FEAT-001 TC-26: nothing is cut off on a small phone with large text',
    (tester) async {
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
    },
  );

  testWidgets(
    'FEAT-001 TC-3: the name and the four buttons keep their full size',
    (tester) async {
      final inter = FontLoader('Inter')
        ..addFont(rootBundle.load('assets/fonts/Inter.ttf'));
      await inter.load();
      await show(tester, size: const Size(360, 640));
      final title = tester.getRect(find.byType(GlassTitle));
      final search = tester.getRect(find.byTooltip('Search'));
      expect(title.height, tester.getSize(find.byType(GlassTitle)).height);
      expect(title.right, lessThanOrEqualTo(search.left));
      expect(tester.getTopRight(find.byTooltip('Alerts, 2 new')).dx, 356);
    },
  );

  testWidgets(
    'FEAT-001 TC-27: the name is read once, as the whole name of the app',
    (tester) async {
      final handle = tester.ensureSemantics();
      await show(tester);
      expect(find.bySemanticsLabel('DK Bond Alert'), findsOneWidget);
      expect(find.bySemanticsLabel('DK'), findsNothing);
      handle.dispose();
    },
  );

  testWidgets('FEAT-001 TC-16: a tap on search and on sync calls its action', (
    tester,
  ) async {
    var searched = 0, synced = 0;
    Future<void> open(SyncStatus sync) => show(
      tester,
      state: FrameState(sync: sync, sinceSync: const Duration(hours: 2)),
      still: true,
      onSearch: () => searched++,
      onSync: () => synced++,
    );
    await open(SyncStatus.idle);
    await tester.tap(find.byTooltip('Search'));
    await tester.tap(find.byType(SyncButton));
    expect((searched, synced), (1, 1));
    await open(SyncStatus.running);
    await tester.tap(find.byType(SyncButton));
    expect(synced, 1);
    await open(SyncStatus.failed);
    await tester.tap(find.byType(SyncButton));
    expect(synced, 2);
  });

  testWidgets(
    'FEAT-001 TC-12 TC-13 TC-14 TC-15 TC-17 TC-18: sync shows its state by the icon, never by words in the bar',
    (tester) async {
      IconButton button() => tester.widget<IconButton>(
        find.descendant(
          of: find.byType(SyncButton),
          matching: find.byType(IconButton),
        ),
      );
      Finder sign(IconData icon) => find.descendant(
        of: find.byType(SyncButton),
        matching: find.byIcon(icon),
      );
      void noWords() => expect(
        find.textContaining(
          RegExp('sync|update|ago|yesterday', caseSensitive: false),
        ),
        findsNothing,
      );

      await show(tester, state: const FrameState());
      expect(button().tooltip, 'Sync, coming soon');
      expect(button().onPressed, isNull);
      noWords();

      await show(tester, onSync: () {}, state: const FrameState());
      expect(button().tooltip, 'Sync, nothing to update yet');
      expect(button().color, AppColor.slate.withValues(alpha: 0.7));
      expect(sign(Icons.check), findsNothing);
      expect(sign(Icons.close), findsNothing);
      noWords();

      await show(
        tester,
        onSync: () {},
        state: const FrameState(sync: SyncStatus.running),
      );
      expect(button().tooltip, 'Syncing…');
      expect(tester.hasRunningAnimations, isTrue);
      noWords();
      await show(
        tester,
        onSync: () {},
        state: const FrameState(sync: SyncStatus.running),
        still: true,
      );
      await tester.pumpAndSettle();
      expect(tester.hasRunningAnimations, isFalse);

      Color back(Finder inside) =>
          (tester
                      .widget<Container>(
                        find
                            .ancestor(
                              of: inside,
                              matching: find.byType(Container),
                            )
                            .first,
                      )
                      .decoration!
                  as ShapeDecoration)
              .color!;

      for (final (since, words, short, color) in const [
        (Duration.zero, 'just now', null, AppColor.success),
        (Duration(minutes: 59), '59 min ago', null, AppColor.success),
        (Duration(hours: 1), '1h ago', '1h', AppColor.notice),
        (Duration(hours: 2), '2h ago', '2h', AppColor.notice),
        (Duration(hours: 11, minutes: 59), '11h ago', '11h', AppColor.notice),
        (Duration(hours: 12), '12h ago', '12h', AppColor.alarm),
        (Duration(hours: 23, minutes: 59), '23h ago', '23h', AppColor.alarm),
        (Duration(hours: 24), '1 day ago', '1d', AppColor.alarm),
        (Duration(days: 30), '30 days ago', '30d', AppColor.alarm),
      ]) {
        await show(
          tester,
          onSync: () {},
          state: FrameState(sinceSync: since),
        );
        expect(button().tooltip, 'Sync now, updated $words');
        final mark = short == null ? sign(Icons.check) : find.text(short);
        expect(mark, findsOneWidget, reason: words);
        expect(back(mark), color, reason: words);
        noWords();
      }

      await show(
        tester,
        onSync: () {},
        state: const FrameState(
          sync: SyncStatus.failed,
          sinceSync: Duration(minutes: 5),
        ),
      );
      expect(button().tooltip, 'Sync failed, last updated 5 min ago');
      expect(button().color, AppColor.alarm);
      expect(sign(Icons.close), findsOneWidget);
      noWords();
      await show(
        tester,
        onSync: () {},
        state: const FrameState(sync: SyncStatus.failed),
      );
      expect(button().tooltip, 'Sync failed, try again');
      expect(button().color, AppColor.alarm);
      expect(sign(Icons.close), findsOneWidget);
    },
  );
}
