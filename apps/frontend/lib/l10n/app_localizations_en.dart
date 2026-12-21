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
  String get starting => 'Starting';

  @override
  String get faultMessage => 'We could not open the app right now.';

  @override
  String get tryAgain => 'Try again';

  @override
  String get faultHelp =>
      'Do not remove the app: this deletes your saved data.';
}
