@Tags(['pictures'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../features/watchlist/feat242_pictures_test.dart'
    show expectPicture, loadAllFonts;

/// Both sentences of the locked board app-start/fault_report.html.
void main() {
  setUpAll(loadAllFonts);

  for (final (name, full) in [('fault_full', true), ('fault_other', false)]) {
    testWidgets('FEAT118 XC10 TC62 the picture $name', (tester) async {
      await expectPicture(tester, name, () async {
        await tester.pumpWidget(
          MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: appTheme,
            localizationsDelegates: AppLocalizations.localizationsDelegates,
            home: FaultPage(onRetry: () {}, storageFull: full),
          ),
        );
        await tester.pump();
        await tester.runAsync(
          () => precacheImage(
            const AssetImage('assets/images/app-icon.png'),
            tester.element(find.byType(Image)),
          ),
        );
        await tester.pumpAndSettle();
      }, whole: false);
    });
  }
}
