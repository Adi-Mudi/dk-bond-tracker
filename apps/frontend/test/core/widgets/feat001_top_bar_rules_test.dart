import 'dart:io';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> show(
  WidgetTester tester,
  FrameState state, {
  VoidCallback? onSync,
}) => tester.pumpWidget(
  MaterialApp(
    theme: appTheme,
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    home: AppFrame(
      state: state,
      selected: 0,
      onSelect: (_) {},
      onToggleAmounts: () {},
      onAlerts: () {},
      onSearch: () {},
      onSync: onSync,
      child: const SizedBox.expand(),
    ),
  ),
);

void main() {
  testWidgets('FEAT-001 TC-21: the bell has no number without new alerts', (
    tester,
  ) async {
    await show(tester, const FrameState());
    expect(find.byTooltip('Alerts'), findsOneWidget);
    expect(tester.widget<Badge>(find.byType(Badge)).isLabelVisible, isFalse);
    expect(find.text('0'), findsOneWidget);
    await show(tester, const FrameState(unreadAlerts: 3));
    expect(find.text('3'), findsOneWidget);
  });

  test('FEAT-001 TC-22: the bar uses no database, file or network', () {
    const allowed = [
      'dart:async',
      'package:flutter/',
      'package:app/core/theme/',
      'package:app/core/widgets/',
      'package:app/l10n/',
    ];
    for (final name in [
      'app_frame',
      'frame_state',
      'glass_title',
      'sync_button',
    ]) {
      final source = File('lib/core/widgets/$name.dart').readAsStringSync();
      final imports = RegExp(
        "^(?:import|export) '([^']+)'",
        multiLine: true,
      ).allMatches(source).map((m) => m[1]!);
      expect(imports, isNotEmpty);
      for (final path in imports) {
        expect(allowed.any(path.startsWith), isTrue, reason: '$name: $path');
      }
    }
  });

  testWidgets('FEAT-001 TC-23: a failed sync says only its fixed words', (
    tester,
  ) async {
    const known = {
      'Sync failed, try again',
      'Sync failed, last updated 5 min ago',
    };
    for (final since in [null, const Duration(minutes: 5)]) {
      await show(
        tester,
        FrameState(sync: SyncStatus.failed, sinceSync: since),
        onSync: () {},
      );
      final names = tester
          .widgetList<Tooltip>(find.byType(Tooltip))
          .map((t) => t.message ?? '')
          .where((t) => t.startsWith('Sync'));
      expect(names, hasLength(1));
      expect(known, contains(names.single));
      expect(
        find.textContaining(RegExp('fail|error|http', caseSensitive: false)),
        findsNothing,
      );
    }
  });

  testWidgets('FEAT-001 TC-24: the bar never syncs without a tap', (
    tester,
  ) async {
    var calls = 0;
    await show(
      tester,
      const FrameState(sinceSync: Duration(days: 2)),
      onSync: () => calls++,
    );
    for (var second = 0; second < 60; second++) {
      await tester.pump(const Duration(seconds: 1));
    }
    expect(calls, 0);
    await tester.tap(find.byTooltip('Sync now, updated 2 days ago'));
    expect(calls, 1);
  });
}
