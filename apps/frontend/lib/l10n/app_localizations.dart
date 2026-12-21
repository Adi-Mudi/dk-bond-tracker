import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[Locale('en')];

  /// Name of the app
  ///
  /// In en, this message translates to:
  /// **'DK Bond Alert'**
  String get appName;

  /// Read aloud while the app starts
  ///
  /// In en, this message translates to:
  /// **'Syncing'**
  String get starting;

  /// Fault page: the one sentence
  ///
  /// In en, this message translates to:
  /// **'We could not open the app right now.'**
  String get faultMessage;

  /// Fault page: button
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get tryAgain;

  /// Fault page: help line while no backup can exist (DRIVE_BACKUP is off)
  ///
  /// In en, this message translates to:
  /// **'Do not remove the app: this deletes your saved data.'**
  String get faultHelp;

  /// Round sign at the right of the top bar
  ///
  /// In en, this message translates to:
  /// **'DK'**
  String get ownerInitials;

  /// Bottom menu
  ///
  /// In en, this message translates to:
  /// **'Dashboard'**
  String get navDashboard;

  /// Bottom menu
  ///
  /// In en, this message translates to:
  /// **'Portfolio'**
  String get navPortfolio;

  /// Bottom menu
  ///
  /// In en, this message translates to:
  /// **'Watchlist'**
  String get navWatchlist;

  /// Bottom menu
  ///
  /// In en, this message translates to:
  /// **'Goals'**
  String get navGoals;

  /// Bottom menu: opens a sheet with four rows
  ///
  /// In en, this message translates to:
  /// **'More'**
  String get navMore;

  /// Row of the More sheet
  ///
  /// In en, this message translates to:
  /// **'Alerts'**
  String get pageAlerts;

  /// Row of the More sheet
  ///
  /// In en, this message translates to:
  /// **'Search'**
  String get pageSearch;

  /// Row of the More sheet
  ///
  /// In en, this message translates to:
  /// **'Settings'**
  String get pageSettings;

  /// Row of the More sheet
  ///
  /// In en, this message translates to:
  /// **'About'**
  String get pageAbout;

  /// Sync pill before the first fetch
  ///
  /// In en, this message translates to:
  /// **'Never synced'**
  String get syncNever;

  /// Sync pill while fetching
  ///
  /// In en, this message translates to:
  /// **'Syncing…'**
  String get syncRunning;

  /// Read aloud: the sync button
  ///
  /// In en, this message translates to:
  /// **'Sync now'**
  String get syncNow;

  /// Read aloud: the red sync button
  ///
  /// In en, this message translates to:
  /// **'Sync failed'**
  String get syncFailed;

  /// Read aloud: the eye button while amounts are hidden
  ///
  /// In en, this message translates to:
  /// **'Show amounts'**
  String get showAmounts;

  /// Read aloud: the eye button while amounts are shown
  ///
  /// In en, this message translates to:
  /// **'Hide amounts'**
  String get hideAmounts;

  /// Read aloud: the round plus button
  ///
  /// In en, this message translates to:
  /// **'Add bond'**
  String get addBond;

  /// Read aloud: the bell with its number
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =0{Alerts} =1{Alerts, 1 new} other{Alerts, {count} new}}'**
  String unreadAlerts(int count);

  /// Lock page: the pill
  ///
  /// In en, this message translates to:
  /// **'App locked'**
  String get appLocked;

  /// Lock page: the one sentence, also shown in Android's unlock window
  ///
  /// In en, this message translates to:
  /// **'Unlock to view your bonds'**
  String get lockMessage;

  /// Lock page: button
  ///
  /// In en, this message translates to:
  /// **'Unlock'**
  String get unlock;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
