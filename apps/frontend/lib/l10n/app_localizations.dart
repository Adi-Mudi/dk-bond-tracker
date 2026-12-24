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

  /// Watchlist: tab
  ///
  /// In en, this message translates to:
  /// **'ADD FORM'**
  String get tabAddForm;

  /// Watchlist: tab
  ///
  /// In en, this message translates to:
  /// **'LEDGER'**
  String get tabLedger;

  /// Add form: title
  ///
  /// In en, this message translates to:
  /// **'Add Bond to Watchlist'**
  String get addFormTitle;

  /// Add form: step
  ///
  /// In en, this message translates to:
  /// **'STEP 01'**
  String get addFormStep;

  /// Add form: above the ISIN field
  ///
  /// In en, this message translates to:
  /// **'Quick ISIN Lookup'**
  String get isinLookupLabel;

  /// Read aloud: the ISIN field
  ///
  /// In en, this message translates to:
  /// **'ISIN'**
  String get isin;

  /// Read aloud: the cross in the ISIN field; empties the ISIN and the fetched facts
  ///
  /// In en, this message translates to:
  /// **'Clear ISIN'**
  String get clearIsin;

  /// Under the ISIN field when it is not a valid ISIN
  ///
  /// In en, this message translates to:
  /// **'Enter the 12-character ISIN, for example INE601U07236.'**
  String get isinInvalid;

  /// Under the ISIN field when it has 12 characters and the last digit does not fit
  ///
  /// In en, this message translates to:
  /// **'This ISIN has a typing mistake. Check each letter and number.'**
  String get isinMistyped;

  /// While typing: the first or second character is wrong
  ///
  /// In en, this message translates to:
  /// **'Character {place} must be {letter}. Indian ISINs start with IN.'**
  String slipCountry(int place, String letter);

  /// While typing: the third character is wrong
  ///
  /// In en, this message translates to:
  /// **'Character 3 is wrong. Companies have E, government bonds a number.'**
  String get slipIssuerType;

  /// While typing: a company ISIN whose fourth character is no number
  ///
  /// In en, this message translates to:
  /// **'Character 4 must be a number when character 3 is E.'**
  String get slipCompany;

  /// While typing: a character that is no letter and no number
  ///
  /// In en, this message translates to:
  /// **'Character {place} must be a letter or a number.'**
  String slipSign(int place);

  /// While typing: the last character is not a number
  ///
  /// In en, this message translates to:
  /// **'Character 12 must be a number.'**
  String get slipLastDigit;

  /// While typing: more than 12 characters
  ///
  /// In en, this message translates to:
  /// **'Too long. An ISIN has 12 characters. The extra one can be anywhere.'**
  String get slipLength;

  /// Under the ISIN field: how many characters are typed
  ///
  /// In en, this message translates to:
  /// **'{count} of {total}'**
  String isinCount(int count, int total);

  /// Above the ISIN field: 12 or more characters with a mistake
  ///
  /// In en, this message translates to:
  /// **'{count} of {total} · check'**
  String isinCountWrong(int count, int total);

  /// While typing: the company code is not in the list of the app
  ///
  /// In en, this message translates to:
  /// **'Please check characters 4 to 7: {code} is no known bond company. If it is right, Fetch still works.'**
  String unknownCompany(String code);

  /// While typing: no Indian security has this type
  ///
  /// In en, this message translates to:
  /// **'Please check characters 8 and 9: {type} is no known security type. If it is right, Fetch still works.'**
  String unknownType(String type);

  /// While typing: the company and how many of its bonds fit the typed characters
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{{company} · 1 bond} other{{company} · {count} bonds}}'**
  String companyBonds(String company, int count);

  /// Under the first five bonds of a company
  ///
  /// In en, this message translates to:
  /// **'Show all {count}'**
  String showAllBonds(int count);

  /// Under the bonds of a company
  ///
  /// In en, this message translates to:
  /// **'Not in the list? Type the full ISIN.'**
  String get bondNotInList;

  /// Read aloud: the green tick when the check digit fits
  ///
  /// In en, this message translates to:
  /// **'ISIN complete'**
  String get isinFits;

  /// Above the ISINs that differ from the typed one by one character that looks alike
  ///
  /// In en, this message translates to:
  /// **'Did you mean? Tap the right one.'**
  String get didYouMean;

  /// Under a suggested ISIN: which character is different
  ///
  /// In en, this message translates to:
  /// **'Character {place}: {meant}, not {typed}'**
  String hintPlace(int place, String meant, String typed);

  /// Under a suggested ISIN: two neighbours were swapped
  ///
  /// In en, this message translates to:
  /// **'Characters {first} and {second} change places'**
  String hintSwapped(int first, int second);

  /// Under a suggested ISIN: one character was too many
  ///
  /// In en, this message translates to:
  /// **'Without character {place}: {typed}'**
  String hintExtra(int place, String typed);

  /// Under a suggested ISIN: one character was missing
  ///
  /// In en, this message translates to:
  /// **'Character {place} was missing: {meant}'**
  String hintMissing(int place, String meant);

  /// Under a suggested ISIN: it stands inside the pasted text
  ///
  /// In en, this message translates to:
  /// **'The ISIN in your text'**
  String get hintInText;

  /// Part of hintPlace: a letter
  ///
  /// In en, this message translates to:
  /// **'letter {sign}'**
  String signLetter(String sign);

  /// Part of hintPlace: a digit
  ///
  /// In en, this message translates to:
  /// **'number {sign}'**
  String signNumber(String sign);

  /// Add form: button
  ///
  /// In en, this message translates to:
  /// **'Fetch'**
  String get fetch;

  /// Offline strip: button
  ///
  /// In en, this message translates to:
  /// **'Retry'**
  String get retry;

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'Checking'**
  String get lookupChecking;

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'Found (NSDL/BSE)'**
  String get lookupFound;

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'Not Found'**
  String get lookupNotFound;

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'Offline'**
  String get lookupOffline;

  /// Offline strip: the one sentence
  ///
  /// In en, this message translates to:
  /// **'Could not reach the depository. What you typed is kept.'**
  String get lookupBanner;

  /// Add form: group title
  ///
  /// In en, this message translates to:
  /// **'A. IDENTITY'**
  String get groupIdentity;

  /// Add form: tag of group A
  ///
  /// In en, this message translates to:
  /// **'NSDL Fetch'**
  String get groupIdentityTag;

  /// Add form: group title
  ///
  /// In en, this message translates to:
  /// **'B. FINANCIAL ECONOMICS'**
  String get groupEconomics;

  /// Add form: group title
  ///
  /// In en, this message translates to:
  /// **'C. STRUCTURE & TERMS'**
  String get groupTerms;

  /// Chip of a fetched fact
  ///
  /// In en, this message translates to:
  /// **'auto'**
  String get autoChip;

  /// Read aloud: the dash of a missing fact
  ///
  /// In en, this message translates to:
  /// **'not available'**
  String get factMissing;

  /// Chip of the fetched ISIN
  ///
  /// In en, this message translates to:
  /// **'ISIN (Locked):'**
  String get isinLocked;

  /// Beside the locked ISIN
  ///
  /// In en, this message translates to:
  /// **'IMMUTABLE'**
  String get isinImmutable;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Company Name'**
  String get factCompany;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Rating'**
  String get factRating;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Rating Agency'**
  String get factAgency;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Coupon (%)'**
  String get factCoupon;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Face Value (₹)'**
  String get factFaceValue;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Payout Cycle'**
  String get factPayoutCycle;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Issuer Type'**
  String get factIssuerType;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Listing Status'**
  String get factListingStatus;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Maturity Date'**
  String get factMaturityDate;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Interest Credit Day'**
  String get factCreditDay;

  /// Fact
  ///
  /// In en, this message translates to:
  /// **'Secured NCD Instrument'**
  String get factSecured;

  /// Under Interest Credit Day
  ///
  /// In en, this message translates to:
  /// **'Day of month the interest amount is credited to registered account.'**
  String get creditDayHelp;

  /// Under Secured NCD Instrument
  ///
  /// In en, this message translates to:
  /// **'Asset-backed issue with senior claim on the issuer.'**
  String get securedHelp;

  /// Read aloud: secured
  ///
  /// In en, this message translates to:
  /// **'Yes'**
  String get yes;

  /// Read aloud: not secured
  ///
  /// In en, this message translates to:
  /// **'No'**
  String get no;

  /// Issuer type
  ///
  /// In en, this message translates to:
  /// **'Corporate bond'**
  String get issuerCorporateBond;

  /// Issuer type
  ///
  /// In en, this message translates to:
  /// **'NCD'**
  String get issuerNcd;

  /// Issuer type
  ///
  /// In en, this message translates to:
  /// **'SDI'**
  String get issuerSdi;

  /// Issuer type
  ///
  /// In en, this message translates to:
  /// **'Government'**
  String get issuerGovernment;

  /// Issuer type
  ///
  /// In en, this message translates to:
  /// **'FD'**
  String get issuerFd;

  /// Issuer type
  ///
  /// In en, this message translates to:
  /// **'NBFC'**
  String get issuerNbfc;

  /// Payout cycle
  ///
  /// In en, this message translates to:
  /// **'Monthly'**
  String get cycleMonthly;

  /// Payout cycle
  ///
  /// In en, this message translates to:
  /// **'Quarterly'**
  String get cycleQuarterly;

  /// Payout cycle
  ///
  /// In en, this message translates to:
  /// **'Half-yearly'**
  String get cycleHalfYearly;

  /// Payout cycle
  ///
  /// In en, this message translates to:
  /// **'Annual'**
  String get cycleAnnual;

  /// Payout cycle
  ///
  /// In en, this message translates to:
  /// **'At maturity'**
  String get cycleAtMaturity;

  /// Listing status
  ///
  /// In en, this message translates to:
  /// **'Listed'**
  String get listingListed;

  /// Listing status
  ///
  /// In en, this message translates to:
  /// **'Unlisted'**
  String get listingUnlisted;

  /// While a source's wait time runs
  ///
  /// In en, this message translates to:
  /// **'{seconds, plural, =1{The depository asked us to wait. Try again in 1 second.} other{The depository asked us to wait. Try again in {seconds} seconds.}}'**
  String lookupWait(int seconds);

  /// Rating agency
  ///
  /// In en, this message translates to:
  /// **'CRISIL'**
  String get agencyCrisil;

  /// Rating agency
  ///
  /// In en, this message translates to:
  /// **'ICRA'**
  String get agencyIcra;

  /// Rating agency
  ///
  /// In en, this message translates to:
  /// **'CARE'**
  String get agencyCare;

  /// Rating agency
  ///
  /// In en, this message translates to:
  /// **'Acuite'**
  String get agencyAcuite;

  /// Rating agency
  ///
  /// In en, this message translates to:
  /// **'India Ratings'**
  String get agencyIndiaRatings;

  /// Rating agency
  ///
  /// In en, this message translates to:
  /// **'Other'**
  String get agencyOther;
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
