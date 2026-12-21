// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appName => 'DK Bond Alert';

  @override
  String get starting => 'Syncing';

  @override
  String get faultMessage => 'We could not open the app right now.';

  @override
  String get tryAgain => 'Try again';

  @override
  String get faultHelp =>
      'Do not remove the app: this deletes your saved data.';

  @override
  String get ownerInitials => 'DK';

  @override
  String get navDashboard => 'Dashboard';

  @override
  String get navPortfolio => 'Portfolio';

  @override
  String get navWatchlist => 'Watchlist';

  @override
  String get navGoals => 'Goals';

  @override
  String get navMore => 'More';

  @override
  String get pageAlerts => 'Alerts';

  @override
  String get pageSearch => 'Search';

  @override
  String get pageSettings => 'Settings';

  @override
  String get pageAbout => 'About';

  @override
  String get syncNever => 'Never synced';

  @override
  String get syncRunning => 'Syncing…';

  @override
  String get syncNow => 'Sync now';

  @override
  String get syncFailed => 'Sync failed';

  @override
  String get showAmounts => 'Show amounts';

  @override
  String get hideAmounts => 'Hide amounts';

  @override
  String get addBond => 'Add bond';

  @override
  String unreadAlerts(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'Alerts, $count new',
      one: 'Alerts, 1 new',
      zero: 'Alerts',
    );
    return '$_temp0';
  }

  @override
  String get appLocked => 'App locked';

  @override
  String get lockMessage => 'Unlock to view your bonds';

  @override
  String get unlock => 'Unlock';
}
