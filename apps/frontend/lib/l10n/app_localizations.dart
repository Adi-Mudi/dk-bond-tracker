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
  /// **'The app could not start. Tap Try again.'**
  String get faultMessage;

  /// Fault page: too little free space to bring the saved data up to date
  ///
  /// In en, this message translates to:
  /// **'Phone storage is full — free some space and try again.'**
  String get faultStorage;

  /// Button of the fault page and of the red strip
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get tryAgain;

  /// Fault page: help line while no backup can exist (DRIVE_BACKUP is off)
  ///
  /// In en, this message translates to:
  /// **'Do not uninstall the app. That deletes your saved data.'**
  String get faultHelp;

  /// Read aloud: the name while a danger alert is not read
  ///
  /// In en, this message translates to:
  /// **'DK Bond Alert, danger alert'**
  String get appNameDanger;

  /// Top bar: the round sign, first part of the name of the app
  ///
  /// In en, this message translates to:
  /// **'DK'**
  String get appNameSign;

  /// Top bar: the second part of the name of the app
  ///
  /// In en, this message translates to:
  /// **'Bond Alert'**
  String get appNameRest;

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

  /// Read aloud: the grey sync button while no bond is saved
  ///
  /// In en, this message translates to:
  /// **'Sync, nothing to update yet'**
  String get syncNothing;

  /// Read aloud: the grey sync button before the first sync, when bonds are saved
  ///
  /// In en, this message translates to:
  /// **'Sync now, not updated yet'**
  String get syncFirst;

  /// Read aloud: the turning sync button
  ///
  /// In en, this message translates to:
  /// **'Syncing…'**
  String get syncRunning;

  /// Time since the last sync: less than a minute
  ///
  /// In en, this message translates to:
  /// **'just now'**
  String get timeNow;

  /// Time since the last sync, less than an hour
  ///
  /// In en, this message translates to:
  /// **'{count} min ago'**
  String timeMinutes(int count);

  /// Time since the last sync, less than a day
  ///
  /// In en, this message translates to:
  /// **'{count}h ago'**
  String timeHours(int count);

  /// Time since the last sync, a day or more
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 day ago} other{{count} days ago}}'**
  String timeDays(int count);

  /// Sign on the sync button, less than a day
  ///
  /// In en, this message translates to:
  /// **'{count}h'**
  String shortHours(int count);

  /// Sign on the sync button, a day or more
  ///
  /// In en, this message translates to:
  /// **'{count}d'**
  String shortDays(int count);

  /// Sync button while syncing is not built yet
  ///
  /// In en, this message translates to:
  /// **'Sync, coming soon'**
  String get syncSoon;

  /// Read aloud: the sync button with the green tick
  ///
  /// In en, this message translates to:
  /// **'Sync now, updated {time}'**
  String syncDone(String time);

  /// Read aloud: the red sync button, never updated before
  ///
  /// In en, this message translates to:
  /// **'Sync failed, try again'**
  String get syncFailed;

  /// Read aloud: the red sync button
  ///
  /// In en, this message translates to:
  /// **'Sync failed, last updated {time}'**
  String syncFailedLast(String time);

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

  /// Label of a part that is not built yet
  ///
  /// In en, this message translates to:
  /// **'COMING SOON'**
  String get comingSoon;

  /// Read aloud: the cross of a sheet
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get close;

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
  /// **'The ISIN is not complete. Enter all 12 characters.'**
  String get isinInvalid;

  /// Under the ISIN field when it has 12 characters and the last digit does not fit
  ///
  /// In en, this message translates to:
  /// **'The last number does not fit. Check the ISIN, or tap Fetch.'**
  String get isinMistyped;

  /// While typing: the first or second character is wrong
  ///
  /// In en, this message translates to:
  /// **'Indian ISINs start with IN. Change character {place} to {letter}.'**
  String slipCountry(int place, String letter);

  /// While typing: the third character is wrong
  ///
  /// In en, this message translates to:
  /// **'Character 3 is wrong. Use E (company) or a number (government).'**
  String get slipIssuerType;

  /// While typing: a company ISIN whose fourth character is no number
  ///
  /// In en, this message translates to:
  /// **'After INE comes a number. Change character 4.'**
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
  /// **'Too long. An ISIN has 12 characters. Delete the extra ones.'**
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
  /// **'Company code {code} is not in our list. Check it, or tap Fetch.'**
  String unknownCompany(String code);

  /// While typing: no Indian security has this type
  ///
  /// In en, this message translates to:
  /// **'Bond type {type} is not in our list. Check it, or tap Fetch.'**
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
  /// **'Swap characters {first} and {second}'**
  String hintSwapped(int first, int second);

  /// Under a suggested ISIN: one character was too many
  ///
  /// In en, this message translates to:
  /// **'Remove character {place}: {typed}'**
  String hintExtra(int place, String typed);

  /// Under a suggested ISIN: one character was missing
  ///
  /// In en, this message translates to:
  /// **'Add {meant} as character {place}'**
  String hintMissing(int place, String meant);

  /// Under a suggested ISIN: it stands inside the pasted text
  ///
  /// In en, this message translates to:
  /// **'ISIN found in your text'**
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

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'Checking'**
  String get lookupChecking;

  /// Under Found: the labels of the boxes whose fact comes from an earlier Fetch; the Developer chose the words (FE-D-23); grey, never a warning
  ///
  /// In en, this message translates to:
  /// **'Bond website down. This is old data: {names}.'**
  String olderFacts(String names);

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'Found'**
  String get lookupFound;

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'Not Found'**
  String get lookupNotFound;

  /// Under Not Found: what to do next
  ///
  /// In en, this message translates to:
  /// **'No bond website knows this ISIN. Check each letter and number.'**
  String get notFoundMessage;

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'Offline'**
  String get lookupOffline;

  /// Red strip: the phone has no connection
  ///
  /// In en, this message translates to:
  /// **'No internet. Turn on Wi-Fi or mobile data.'**
  String get offlineMessage;

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'No answer'**
  String get lookupNoAnswer;

  /// Red strip while Fetch counts down: no bond website answered
  ///
  /// In en, this message translates to:
  /// **'{seconds, plural, =1{Bond websites down. Tap Fetch again in 1 second.} other{Bond websites down. Tap Fetch again in {seconds} seconds.}}'**
  String noAnswerWait(int seconds);

  /// Red strip when the countdown is over: no bond website answered
  ///
  /// In en, this message translates to:
  /// **'Bond websites down. Tap Fetch again.'**
  String get noAnswerMessage;

  /// Lookup state
  ///
  /// In en, this message translates to:
  /// **'App error'**
  String get lookupAppError;

  /// Red strip: a fault inside the app
  ///
  /// In en, this message translates to:
  /// **'The app had a problem. Please try again.'**
  String get appErrorMessage;

  /// Add form: group title
  ///
  /// In en, this message translates to:
  /// **'A. IDENTITY'**
  String get groupIdentity;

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

  /// Read aloud: the dash of a missing fact
  ///
  /// In en, this message translates to:
  /// **'not available'**
  String get factMissing;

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

  /// Field the owner types
  ///
  /// In en, this message translates to:
  /// **'Expected Yield (%)'**
  String get expectedYield;

  /// Example in the empty Expected Yield field
  ///
  /// In en, this message translates to:
  /// **'e.g. 9.65'**
  String get expectedYieldHint;

  /// Message under a typed percent that is not a number
  ///
  /// In en, this message translates to:
  /// **'Use only numbers and a point, for example 9.65.'**
  String get percentNotNumber;

  /// Message under a typed percent below 0 or above 100
  ///
  /// In en, this message translates to:
  /// **'Enter a number from 0 to 100.'**
  String get percentOutOfRange;

  /// Message under a typed percent with 3 or more decimals
  ///
  /// In en, this message translates to:
  /// **'Use at most 2 decimals, for example 9.65.'**
  String get percentTooManyDecimals;

  /// Title of the group the owner types
  ///
  /// In en, this message translates to:
  /// **'D. TARGET PARAMETERS'**
  String get groupTarget;

  /// Field the owner types
  ///
  /// In en, this message translates to:
  /// **'Target Invested (₹)'**
  String get targetInvested;

  /// Example in the empty Target Invested field
  ///
  /// In en, this message translates to:
  /// **'e.g. 2,00,000'**
  String get targetInvestedHint;

  /// Field the owner types
  ///
  /// In en, this message translates to:
  /// **'Planned Quantity'**
  String get plannedQuantity;

  /// Example in the empty Planned Quantity field
  ///
  /// In en, this message translates to:
  /// **'e.g. 200'**
  String get plannedQuantityHint;

  /// Message under a typed amount that is not a number
  ///
  /// In en, this message translates to:
  /// **'Amount: use only numbers and a point, for example 2,00,000.'**
  String get amountNotNumber;

  /// Message under a typed amount of 0 or less
  ///
  /// In en, this message translates to:
  /// **'Amount: enter more than 0.'**
  String get amountNotAboveZero;

  /// Message under a typed amount with 3 or more decimals
  ///
  /// In en, this message translates to:
  /// **'Amount: use at most 2 decimals, for example 1,500.50.'**
  String get amountTooManyDecimals;

  /// Message under a typed amount above the limit of the contract
  ///
  /// In en, this message translates to:
  /// **'Amount: too large. Check it.'**
  String get amountTooLarge;

  /// Message under a typed quantity that is not a whole number
  ///
  /// In en, this message translates to:
  /// **'Quantity: enter a whole number, for example 200.'**
  String get quantityNotWhole;

  /// Message under a typed quantity below 1 or above the limit
  ///
  /// In en, this message translates to:
  /// **'Quantity: enter 1 to 1,00,00,000 units.'**
  String get quantityOutOfRange;

  /// Worked out from the two fields of group D
  ///
  /// In en, this message translates to:
  /// **'Value per unit'**
  String get valuePerUnit;

  /// Under Value per unit
  ///
  /// In en, this message translates to:
  /// **'= Target Invested ÷ Planned Quantity'**
  String get valuePerUnitHow;

  /// Value per unit of less than half a paisa
  ///
  /// In en, this message translates to:
  /// **'Below {value}'**
  String valueBelow(String value);

  /// In place of an amount of the owner while Hide amounts is on
  ///
  /// In en, this message translates to:
  /// **'••••'**
  String get amountDots;

  /// What a screen reader says in place of a hidden amount
  ///
  /// In en, this message translates to:
  /// **'hidden'**
  String get amountHidden;

  /// Field the owner types
  ///
  /// In en, this message translates to:
  /// **'Broker Platform'**
  String get broker;

  /// In the empty Broker Platform field
  ///
  /// In en, this message translates to:
  /// **'Type or select a broker'**
  String get brokerHint;

  /// Message under a broker name that is too long
  ///
  /// In en, this message translates to:
  /// **'Broker: use at most 60 characters.'**
  String get brokerTooLong;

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
  /// **'Security'**
  String get factSecured;

  /// Switched-off field, COMING SOON
  ///
  /// In en, this message translates to:
  /// **'Default History'**
  String get defaultHistory;

  /// In the switched-off Default History box; must never sound like a good result
  ///
  /// In en, this message translates to:
  /// **'Not checked yet'**
  String get defaultHistoryOff;

  /// Under Default History
  ///
  /// In en, this message translates to:
  /// **'Later, the app will check if this company ever missed a payment on any of its bonds.'**
  String get defaultHistoryHelp;

  /// Rating of a bond that no agency rates
  ///
  /// In en, this message translates to:
  /// **'Unrated'**
  String get unrated;

  /// Under Unrated
  ///
  /// In en, this message translates to:
  /// **'No agency has rated this bond. Treat it as high risk.'**
  String get unratedNote;

  /// Title of the red box under Rating
  ///
  /// In en, this message translates to:
  /// **'Danger: {what}'**
  String ratingDanger(String what);

  /// An agency lowered its rating
  ///
  /// In en, this message translates to:
  /// **'{agency} lowered it'**
  String agencyLowered(String agency);

  /// As agencyLowered, when the rating before is not known
  ///
  /// In en, this message translates to:
  /// **'{agency} lowered it to {rating}'**
  String agencyLoweredTo(String agency, String rating);

  /// The rating is lower than the first one
  ///
  /// In en, this message translates to:
  /// **'{agency} below first rating'**
  String agencyBelowFirst(String agency);

  /// The rating is lower than the first one that is known
  ///
  /// In en, this message translates to:
  /// **'{agency} below first known rating'**
  String agencyBelowKnown(String agency);

  /// An agency raised its rating
  ///
  /// In en, this message translates to:
  /// **'{agency} raised it'**
  String agencyRaised(String agency);

  /// As agencyRaised, when the rating before is not known
  ///
  /// In en, this message translates to:
  /// **'{agency} raised it to {rating}'**
  String agencyRaisedTo(String agency, String rating);

  /// Two or more agencies are in the red box
  ///
  /// In en, this message translates to:
  /// **'{count} agencies lowered it'**
  String agenciesLowered(int count);

  /// As agenciesLowered, when none of them lowered it lately
  ///
  /// In en, this message translates to:
  /// **'{count} agencies below first rating'**
  String agenciesBelowFirst(int count);

  /// Two or more agencies raised their rating
  ///
  /// In en, this message translates to:
  /// **'{count} agencies raised it'**
  String agenciesRaised(int count);

  /// A change of a rating
  ///
  /// In en, this message translates to:
  /// **'{from} to {to}'**
  String ratingStep(String from, String to);

  /// A lowering in the row of an agency, when the rating before is not known
  ///
  /// In en, this message translates to:
  /// **'lowered to {rating}'**
  String ratingStepTo(String rating);

  /// A raise in the row of an agency, when the rating before is not known
  ///
  /// In en, this message translates to:
  /// **'raised to {rating}'**
  String ratingStepUp(String rating);

  /// A rating or a change with its month and year
  ///
  /// In en, this message translates to:
  /// **'{what} in {month}'**
  String ratingIn(String what, String month);

  /// A rating or a change without a day
  ///
  /// In en, this message translates to:
  /// **'{what}, date not known'**
  String ratingNoDate(String what);

  /// The month of a change, alone in its row
  ///
  /// In en, this message translates to:
  /// **'In {month}'**
  String changeIn(String month);

  /// In the row of an agency: its first rating and the month of it
  ///
  /// In en, this message translates to:
  /// **'below {rating} of {month}'**
  String belowRating(String rating, String month);

  /// As belowRating, without a day
  ///
  /// In en, this message translates to:
  /// **'below {rating}, date not known'**
  String belowRatingNoDate(String rating);

  /// A row that starts with the agency
  ///
  /// In en, this message translates to:
  /// **'{agency}: {what}'**
  String ofAgency(String agency, String what);

  /// The first rating of the bond
  ///
  /// In en, this message translates to:
  /// **'First rating: {what}'**
  String firstRatingWas(String what);

  /// The oldest rating that is known
  ///
  /// In en, this message translates to:
  /// **'First known: {what}'**
  String firstKnownWas(String what);

  /// Early warning
  ///
  /// In en, this message translates to:
  /// **'{agency} watches this rating, it may be lowered'**
  String agencyWatches(String agency);

  /// Title of the list of ratings, when they differ
  ///
  /// In en, this message translates to:
  /// **'Agencies differ'**
  String get agenciesDiffer;

  /// Title of the list of ratings, when they agree
  ///
  /// In en, this message translates to:
  /// **'All ratings'**
  String get allRatings;

  /// Under the list of ratings
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{and 1 more agency} other{and {count} more agencies}}'**
  String moreAgencies(int count);

  /// In place of month and year
  ///
  /// In en, this message translates to:
  /// **'Date not known'**
  String get dateNotKnown;

  /// Title of the box for a rating with (CE)
  ///
  /// In en, this message translates to:
  /// **'Extra support (CE)'**
  String get extraSupport;

  /// Under Extra support (CE)
  ///
  /// In en, this message translates to:
  /// **'A guarantee or similar support makes this rating higher.'**
  String get extraSupportNote;

  /// Row under the ratings and title of its window
  ///
  /// In en, this message translates to:
  /// **'Rating history'**
  String get ratingHistory;

  /// Opens a window with details
  ///
  /// In en, this message translates to:
  /// **'More'**
  String get more;

  /// Read aloud: More beside Rating history
  ///
  /// In en, this message translates to:
  /// **'More about the rating history'**
  String get moreRatingHistory;

  /// Read aloud: More under Security
  ///
  /// In en, this message translates to:
  /// **'More. How is it secured?'**
  String get moreSecurity;

  /// In the window Rating history
  ///
  /// In en, this message translates to:
  /// **'Lowered'**
  String get changeLowered;

  /// In the window Rating history
  ///
  /// In en, this message translates to:
  /// **'Raised'**
  String get changeRaised;

  /// In the window Rating history
  ///
  /// In en, this message translates to:
  /// **'First rating'**
  String get changeFirstRating;

  /// In the window Rating history
  ///
  /// In en, this message translates to:
  /// **'First known'**
  String get changeFirstKnown;

  /// In the window Rating history
  ///
  /// In en, this message translates to:
  /// **'Withdrawn'**
  String get changeWithdrawn;

  /// Beside the newest day of a rating, in the list and in the window Rating history
  ///
  /// In en, this message translates to:
  /// **'Latest'**
  String get ratingLatest;

  /// In the window Rating history: the same rating after a withdrawal
  ///
  /// In en, this message translates to:
  /// **'Rated again'**
  String get changeRatedAgain;

  /// Read aloud in place of the line of a withdrawn rating
  ///
  /// In en, this message translates to:
  /// **'no rating'**
  String get noRating;

  /// Value of the box Security
  ///
  /// In en, this message translates to:
  /// **'Secured'**
  String get secured;

  /// Tag in the box Security
  ///
  /// In en, this message translates to:
  /// **'{percent}% covered'**
  String covered(String percent);

  /// Tag in the box Security
  ///
  /// In en, this message translates to:
  /// **'Cover not known'**
  String get coverNotKnown;

  /// Under Security
  ///
  /// In en, this message translates to:
  /// **'Assets cover {percent}% of principal.'**
  String coverPrincipal(String percent);

  /// Under Security
  ///
  /// In en, this message translates to:
  /// **'Assets cover {percent}% of principal and interest.'**
  String coverPrincipalAndInterest(String percent);

  /// Under Security, when only the text of the website is known
  ///
  /// In en, this message translates to:
  /// **'Asset cover not known.'**
  String get coverNoPercent;

  /// Under Security
  ///
  /// In en, this message translates to:
  /// **'Asset details not known.'**
  String get coverNothing;

  /// Title of the window of Security
  ///
  /// In en, this message translates to:
  /// **'How is it secured?'**
  String get howSecured;

  /// In the window of Security
  ///
  /// In en, this message translates to:
  /// **'The company pledged assets for this bond. If it cannot pay, these assets can be sold to pay you back.'**
  String get howSecuredText;

  /// In the window of Security, before the text
  ///
  /// In en, this message translates to:
  /// **'Text of the website:'**
  String get websiteText;

  /// Maturity Date of a bond that never ends
  ///
  /// In en, this message translates to:
  /// **'No end date'**
  String get noEndDate;

  /// Risk sign and wait before Save: a bond without an end date
  ///
  /// In en, this message translates to:
  /// **'This bond never ends. You get your money back only if the company pays it back early, or if you sell it.'**
  String get noEndDateNote;

  /// Under the risk signs
  ///
  /// In en, this message translates to:
  /// **'This bond already ended on {date}. You cannot buy it any more.'**
  String endedNote(String date);

  /// Name in the line of risk signs
  ///
  /// In en, this message translates to:
  /// **'Already ended'**
  String get riskEnded;

  /// Card of a bond that is over
  ///
  /// In en, this message translates to:
  /// **'Ended {date}'**
  String watchEnded(String date);

  /// Name in the line of risk signs
  ///
  /// In en, this message translates to:
  /// **'Rating lowered'**
  String get riskLowered;

  /// Name in the line of risk signs
  ///
  /// In en, this message translates to:
  /// **'Low asset cover'**
  String get riskLowCover;

  /// Rating agency of an unrated bond
  ///
  /// In en, this message translates to:
  /// **'None'**
  String get noAgency;

  /// Rating and its agency, when no website gave them
  ///
  /// In en, this message translates to:
  /// **'Not known'**
  String get ratingUnknown;

  /// Under Not known
  ///
  /// In en, this message translates to:
  /// **'Rating not known. Tap Fetch again.'**
  String get ratingUnknownNote;

  /// Under a rating of BB+ or lower
  ///
  /// In en, this message translates to:
  /// **'High risk: you may not get your money back.'**
  String get lowRatingNote;

  /// Value of the box Security, when the bond is not secured
  ///
  /// In en, this message translates to:
  /// **'Unsecured'**
  String get unsecured;

  /// Under Unsecured
  ///
  /// In en, this message translates to:
  /// **'No assets protect your money.'**
  String get unsecuredNote;

  /// Under Payout Cycle: a missed payment shows only at the end
  ///
  /// In en, this message translates to:
  /// **'All interest comes on {date}. No early warning.'**
  String atMaturityNote(String date);

  /// As atMaturityNote, when the date is not known
  ///
  /// In en, this message translates to:
  /// **'All interest comes when the bond ends. No early warning.'**
  String get atMaturityNoteNoDate;

  /// Coupon 0
  ///
  /// In en, this message translates to:
  /// **'No coupon'**
  String get noCoupon;

  /// Under Coupon
  ///
  /// In en, this message translates to:
  /// **'Zero coupon bond: no interest on the way. All your money comes on {date}.'**
  String zeroCouponNote(String date);

  /// As zeroCouponNote, when the date is not known
  ///
  /// In en, this message translates to:
  /// **'Zero coupon bond: no interest on the way. All your money comes when the bond ends.'**
  String get zeroCouponNoteNoDate;

  /// Under Coupon, only when a website calls the bond so
  ///
  /// In en, this message translates to:
  /// **'Deep discount bond: it pays little interest and is sold far below its face value.'**
  String get deepDiscountNote;

  /// Under Interest Credit Day; the date a website gave
  ///
  /// In en, this message translates to:
  /// **'Next interest: {date}'**
  String nextInterest(String date);

  /// Under Interest Credit Day; the date the app worked out
  ///
  /// In en, this message translates to:
  /// **'Next interest: {date} (estimated)'**
  String nextInterestEstimated(String date);

  /// Name of a rating in the line of risk signs
  ///
  /// In en, this message translates to:
  /// **'Rating {rating}'**
  String riskRating(String rating);

  /// Under Found
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 risk sign: {signs}} other{{count} risk signs: {signs}}}'**
  String riskSummary(int count, String signs);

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
  /// **'{seconds, plural, =1{A bond website asked us to wait. Try again in 1 second.} other{A bond website asked us to wait. Try again in {seconds} seconds.}}'**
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
  /// **'Another agency'**
  String get agencyOther;

  /// Read aloud: the pencil of a box
  ///
  /// In en, this message translates to:
  /// **'Edit {name}'**
  String editFact(String name);

  /// Read aloud: the box holds a value of the owner
  ///
  /// In en, this message translates to:
  /// **'your value'**
  String get yourValue;

  /// Under a box with an own value that differs
  ///
  /// In en, this message translates to:
  /// **'You changed this. Website: {value}'**
  String youChanged(String value);

  /// Details: under a fact with an own value that differs
  ///
  /// In en, this message translates to:
  /// **'You typed this. Website: {value}'**
  String typedWebsite(String value);

  /// Details after a Sync: the value of the website before and now; the value of now stands last
  ///
  /// In en, this message translates to:
  /// **'{before} → {now}'**
  String beforeNow(String before, String now);

  /// Under Security after a Sync: the asset cover before
  ///
  /// In en, this message translates to:
  /// **'Cover {percent}%'**
  String coverBefore(String percent);

  /// Blue line above the filters after a Sync
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 bond has new details} other{{count} bonds have new details}}'**
  String newDetails(int count);

  /// Tag on the card of a bond with new details
  ///
  /// In en, this message translates to:
  /// **'New'**
  String get newTag;

  /// Above Save
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{You changed 1 detail} other{You changed {count} details}}'**
  String youChangedCount(int count);

  /// Above Save: one changed box
  ///
  /// In en, this message translates to:
  /// **'{name} does not match the website. Check it, or save as it is.'**
  String changedOne(String name);

  /// Above Save: the changed boxes
  ///
  /// In en, this message translates to:
  /// **'{names} and {last} do not match the website. Check them, or save as they are.'**
  String changedMany(String names, String last);

  /// Read aloud: the box holds a value of a website
  ///
  /// In en, this message translates to:
  /// **'from the website'**
  String get fromWebsite;

  /// Under a box with an own value
  ///
  /// In en, this message translates to:
  /// **'Website: nothing found'**
  String get websiteNothing;

  /// Brings the value of the website back
  ///
  /// In en, this message translates to:
  /// **'Use it'**
  String get useIt;

  /// Read aloud: the button Use it
  ///
  /// In en, this message translates to:
  /// **'Use the website\'s value for {name}'**
  String useWebsite(String name);

  /// Under Rating
  ///
  /// In en, this message translates to:
  /// **'Your rating {own} is better than the website: {website}'**
  String betterRating(String own, String website);

  /// Under Rating
  ///
  /// In en, this message translates to:
  /// **'To keep you safe, the app uses {website} for its warnings.'**
  String betterRatingHelp(String website);

  /// Under Rating
  ///
  /// In en, this message translates to:
  /// **'No website confirms this rating.'**
  String get noWebsiteRating;

  /// Under Interest Credit Day
  ///
  /// In en, this message translates to:
  /// **'This bond pays at maturity. Change the Payout Cycle first.'**
  String get atMaturityClosed;

  /// Wrong own company name
  ///
  /// In en, this message translates to:
  /// **'Use at most 120 characters.'**
  String get companyTooLong;

  /// Wrong own coupon
  ///
  /// In en, this message translates to:
  /// **'Enter a number from 0 to 100, for example 8.34.'**
  String get couponWrong;

  /// Wrong own face value
  ///
  /// In en, this message translates to:
  /// **'Enter an amount from ₹0.01 to ₹1,00,00,00,000.'**
  String get faceValueWrong;

  /// Wrong own credit day
  ///
  /// In en, this message translates to:
  /// **'Enter a day from 1 to 31.'**
  String get creditDayWrong;

  /// Add form: field
  ///
  /// In en, this message translates to:
  /// **'Source Note'**
  String get sourceNote;

  /// Add form: hint
  ///
  /// In en, this message translates to:
  /// **'Where you found this bond'**
  String get sourceNoteHint;

  /// Add form: message
  ///
  /// In en, this message translates to:
  /// **'Source Note: use at most 200 characters.'**
  String get sourceNoteTooLong;

  /// Add form: button
  ///
  /// In en, this message translates to:
  /// **'Save to Watchlist'**
  String get saveToWatchlist;

  /// Edit target: button
  ///
  /// In en, this message translates to:
  /// **'Save changes'**
  String get saveChanges;

  /// Add form: button
  ///
  /// In en, this message translates to:
  /// **'I already bought this bond'**
  String get alreadyBought;

  /// Button
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get cancel;

  /// Add form: Save before a Fetch
  ///
  /// In en, this message translates to:
  /// **'Enter an ISIN and tap Fetch first.'**
  String get fetchFirst;

  /// Save refused
  ///
  /// In en, this message translates to:
  /// **'{isin} already in watchlist (Broker: {broker})'**
  String refusedSame(String isin, String broker);

  /// Save refused
  ///
  /// In en, this message translates to:
  /// **'Choose another broker, or change the saved bond.'**
  String get refusedSameHelp;

  /// Save refused
  ///
  /// In en, this message translates to:
  /// **'You already watch another bond of this company'**
  String get refusedCompany;

  /// Save refused
  ///
  /// In en, this message translates to:
  /// **'{bond}. Remove it first, or add a bond of another company.'**
  String refusedCompanyHelp(String bond);

  /// Save changes refused
  ///
  /// In en, this message translates to:
  /// **'This bond was changed or removed meanwhile'**
  String get changedMeanwhile;

  /// Save changes refused
  ///
  /// In en, this message translates to:
  /// **'Tap Cancel and open it again.'**
  String get changedMeanwhileHelp;

  /// Save failed
  ///
  /// In en, this message translates to:
  /// **'Could not save the bond'**
  String get saveFailed;

  /// Save failed
  ///
  /// In en, this message translates to:
  /// **'Your typed values are still here.'**
  String get saveFailedHelp;

  /// Button
  ///
  /// In en, this message translates to:
  /// **'Dismiss'**
  String get dismiss;

  /// Ledger after Save
  ///
  /// In en, this message translates to:
  /// **'Saved to Watchlist'**
  String get saved;

  /// Wait before Save, orange
  ///
  /// In en, this message translates to:
  /// **'Riskier bond: {rating}'**
  String riskierBond(String rating);

  /// Wait before Save, red
  ///
  /// In en, this message translates to:
  /// **'High risk bond: {rating}'**
  String highRiskBond(String rating);

  /// Wait before Save, red
  ///
  /// In en, this message translates to:
  /// **'High risk bond: rating not known'**
  String get highRiskUnknown;

  /// Wait before Save
  ///
  /// In en, this message translates to:
  /// **'Rating {rating} · {agency}'**
  String ratingBy(String rating, String agency);

  /// Wait before Save
  ///
  /// In en, this message translates to:
  /// **'No agency has rated this bond'**
  String get noAgencyRated;

  /// Wait before Save
  ///
  /// In en, this message translates to:
  /// **'Rating not known'**
  String get ratingNotKnown;

  /// Wait before Save
  ///
  /// In en, this message translates to:
  /// **'{rating} is riskier than A. In bad times the company may have trouble paying you.'**
  String riskierWhy(String rating);

  /// Wait before Save
  ///
  /// In en, this message translates to:
  /// **'Treat it as high risk.'**
  String get treatAsHigh;

  /// Wait before Save
  ///
  /// In en, this message translates to:
  /// **'No website told the rating. Treat it as high risk.'**
  String get noWebsiteTold;

  /// Wait before Save
  ///
  /// In en, this message translates to:
  /// **'{seconds, plural, =1{Save anyway in 1 second} other{Save anyway in {seconds} seconds}}'**
  String saveAnywayIn(int seconds);

  /// Save button after Go back
  ///
  /// In en, this message translates to:
  /// **'{seconds, plural, =1{Save to Watchlist in 1 second} other{Save to Watchlist in {seconds} seconds}}'**
  String saveIn(int seconds);

  /// Wait before Save, time over
  ///
  /// In en, this message translates to:
  /// **'I understand, save anyway'**
  String get understand;

  /// Button
  ///
  /// In en, this message translates to:
  /// **'Go back'**
  String get goBack;

  /// Ledger: number
  ///
  /// In en, this message translates to:
  /// **'WATCHING'**
  String get statWatching;

  /// Ledger: number
  ///
  /// In en, this message translates to:
  /// **'ALERTS'**
  String get statAlerts;

  /// Ledger: beside the number
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =0{nothing yet} =1{bond} other{bonds}}'**
  String bondsWatched(int count);

  /// Ledger: beside the number
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =0{all clear} =1{rating lowered} other{ratings lowered}}'**
  String ratingsLowered(int count);

  /// Tag of the red card
  ///
  /// In en, this message translates to:
  /// **'Critical'**
  String get critical;

  /// Red card: button
  ///
  /// In en, this message translates to:
  /// **'See details'**
  String get seeDetails;

  /// Tag of a company
  ///
  /// In en, this message translates to:
  /// **'Danger'**
  String get tierDanger;

  /// Tag of a company
  ///
  /// In en, this message translates to:
  /// **'Maturing'**
  String get tierMaturing;

  /// Tag of a company
  ///
  /// In en, this message translates to:
  /// **'Watching'**
  String get tierWatching;

  /// Tag of a company
  ///
  /// In en, this message translates to:
  /// **'Ended'**
  String get tierMatured;

  /// Ledger: chip that shows every group
  ///
  /// In en, this message translates to:
  /// **'All'**
  String get groupAll;

  /// Read aloud: a chip of the ledger
  ///
  /// In en, this message translates to:
  /// **'{name}, {count, plural, =1{1 bond} other{{count} bonds}}'**
  String groupSpoken(String name, int count);

  /// Ledger: beside the order
  ///
  /// In en, this message translates to:
  /// **'Sorted by'**
  String get sortedBy;

  /// Ledger: order
  ///
  /// In en, this message translates to:
  /// **'Months left'**
  String get sortMonths;

  /// Ledger: order
  ///
  /// In en, this message translates to:
  /// **'Fewest first, then higher yield'**
  String get sortMonthsHelp;

  /// Ledger: order
  ///
  /// In en, this message translates to:
  /// **'Highest first, then fewer months'**
  String get sortYieldHelp;

  /// Ledger: order
  ///
  /// In en, this message translates to:
  /// **'Company name'**
  String get sortCompany;

  /// Ledger: order
  ///
  /// In en, this message translates to:
  /// **'A to Z'**
  String get sortCompanyHelp;

  /// Company card
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 broker} other{{count} brokers}}'**
  String brokers(int count);

  /// Company card
  ///
  /// In en, this message translates to:
  /// **'{days, plural, =0{Ends today} =1{Ends in 1 day} other{Ends in {days} days}}'**
  String endsIn(int days);

  /// Row of a bond
  ///
  /// In en, this message translates to:
  /// **'No broker'**
  String get noBroker;

  /// Read aloud: the row of a broker, a tap opens Details
  ///
  /// In en, this message translates to:
  /// **'Details of {isin}, {broker}'**
  String detailsOf(String isin, String broker);

  /// Button
  ///
  /// In en, this message translates to:
  /// **'Move to Portfolio'**
  String get moveToPortfolio;

  /// Move to Portfolio. Under Invested Amount: a sign above the maximum is not taken, or the engine answers companyLimitExceeded
  ///
  /// In en, this message translates to:
  /// **'Maximum {amount} for one company. You cannot enter more.'**
  String moveMaximum(String amount);

  /// Button
  ///
  /// In en, this message translates to:
  /// **'Browse NSDL Depository List'**
  String get browseNsdl;

  /// Empty ledger
  ///
  /// In en, this message translates to:
  /// **'No bonds in your watchlist yet'**
  String get emptyTitle;

  /// Empty ledger
  ///
  /// In en, this message translates to:
  /// **'Tap + and enter an ISIN to add your first bond.'**
  String get emptyText;

  /// Empty ledger: button
  ///
  /// In en, this message translates to:
  /// **'+ Add first bond'**
  String get addFirstBond;

  /// Read aloud: grey cards
  ///
  /// In en, this message translates to:
  /// **'Loading your bonds'**
  String get loading;

  /// Ledger: error
  ///
  /// In en, this message translates to:
  /// **'Could not load your watchlist'**
  String get loadFailed;

  /// Ledger: error
  ///
  /// In en, this message translates to:
  /// **'Your bonds are safe on this phone.'**
  String get loadFailedHelp;

  /// Details: error
  ///
  /// In en, this message translates to:
  /// **'Could not load this bond'**
  String get bondFailed;

  /// Ledger: button
  ///
  /// In en, this message translates to:
  /// **'Load More'**
  String get loadMore;

  /// Ledger: button
  ///
  /// In en, this message translates to:
  /// **'TOP'**
  String get top;

  /// Read aloud: the button TOP
  ///
  /// In en, this message translates to:
  /// **'Back to the top'**
  String get backToTop;

  /// Watchlist: tab
  ///
  /// In en, this message translates to:
  /// **'LEDGER {count}'**
  String tabLedgerCount(int count);

  /// Ledger: Sync too early
  ///
  /// In en, this message translates to:
  /// **'{seconds, plural, =1{Synced just now. Tap Sync again in 1 second.} other{Synced just now. Tap Sync again in {seconds} seconds.}}'**
  String syncWait(int seconds);

  /// Ledger: Sync failed
  ///
  /// In en, this message translates to:
  /// **'Could not sync your watchlist'**
  String get syncProblem;

  /// Ledger: Sync failed
  ///
  /// In en, this message translates to:
  /// **'No internet. You see the bonds saved on this phone.'**
  String get syncOffline;

  /// Ledger: Sync failed
  ///
  /// In en, this message translates to:
  /// **'Bond websites down. You see the bonds saved on this phone.'**
  String get syncNoAnswer;

  /// Ledger: a Sync without NSE
  ///
  /// In en, this message translates to:
  /// **'NSE did not answer. Liquidity is from {day}. Tap Sync again later.'**
  String nseSilent(String day);

  /// Ledger: a Sync without NSE, and no trading data on the phone
  ///
  /// In en, this message translates to:
  /// **'NSE did not answer. Tap Sync again later.'**
  String get nseSilentNoData;

  /// Ledger: a button that comes later, under a Sync without NSE
  ///
  /// In en, this message translates to:
  /// **'Report'**
  String get report;

  /// Dark line after a tap on the copy sign
  ///
  /// In en, this message translates to:
  /// **'ISIN copied: {isin}'**
  String isinCopied(String isin);

  /// Read aloud: the copy sign
  ///
  /// In en, this message translates to:
  /// **'Copy ISIN {isin}'**
  String copyIsin(String isin);

  /// Company card without a name
  ///
  /// In en, this message translates to:
  /// **'Company name missing'**
  String get companyMissing;

  /// Dark line after Dismiss
  ///
  /// In en, this message translates to:
  /// **'Alert dismissed'**
  String get alertDismissed;

  /// Button of the dark line after Dismiss
  ///
  /// In en, this message translates to:
  /// **'Undo'**
  String get undo;

  /// Red box of a failed Sync: button while the engine makes it wait
  ///
  /// In en, this message translates to:
  /// **'{seconds, plural, =1{Try again in 1 second} other{Try again in {seconds} seconds}}'**
  String tryAgainIn(int seconds);

  /// Remove window
  ///
  /// In en, this message translates to:
  /// **'A pasted ISIN is not accepted.'**
  String get removePasted;

  /// Add form: beside the titles A, B and C
  ///
  /// In en, this message translates to:
  /// **'All needed'**
  String get allNeeded;

  /// Add form: beside the title D
  ///
  /// In en, this message translates to:
  /// **'Optional'**
  String get optional;

  /// Add form: under an empty box after Save
  ///
  /// In en, this message translates to:
  /// **'Needed'**
  String get needed;

  /// Save refused: boxes are empty
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 detail still needed} other{{count} details still needed}}'**
  String detailsNeeded(int count);

  /// Save refused: no website told anything
  ///
  /// In en, this message translates to:
  /// **'Fill them in from the page of your broker, or tap Fetch again later.'**
  String get detailsNeededHelp;

  /// Company card of an older entry
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 detail missing} other{{count} details missing}}'**
  String detailsMissing(int count);

  /// Company card of an older entry: button
  ///
  /// In en, this message translates to:
  /// **'Fill in'**
  String get fillIn;

  /// Read aloud: the button Fill in
  ///
  /// In en, this message translates to:
  /// **'Fill in the details of {isin}, {broker}'**
  String fillInOf(String isin, String broker);

  /// In the empty box Company Name
  ///
  /// In en, this message translates to:
  /// **'Type the company name'**
  String get companyHint;

  /// In an empty box with a list
  ///
  /// In en, this message translates to:
  /// **'Choose'**
  String get choose;

  /// In the empty box Coupon
  ///
  /// In en, this message translates to:
  /// **'e.g. 9.50'**
  String get couponHint;

  /// In the empty box Face Value
  ///
  /// In en, this message translates to:
  /// **'e.g. 1,000'**
  String get faceValueHint;

  /// In the empty box Interest Credit Day
  ///
  /// In en, this message translates to:
  /// **'e.g. 31'**
  String get creditDayHint;

  /// How long the bond still runs
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 month left} other{{count} months left}}'**
  String monthsLeft(int count);

  /// How long the bond still runs, less than one month
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =0{Ends today} =1{1 day left} other{{count} days left}}'**
  String daysLeft(int count);

  /// Payout box
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 interest payment left} other{{count} interest payments left}}'**
  String paymentsLeft(int count);

  /// Payout box: a bond that pays only at the end, also a zero coupon bond
  ///
  /// In en, this message translates to:
  /// **'No interest until maturity'**
  String get noInterestUntilMaturity;

  /// Payout box, under No interest until maturity
  ///
  /// In en, this message translates to:
  /// **'Paid once: {date}'**
  String paidOnce(String date);

  /// Payout box
  ///
  /// In en, this message translates to:
  /// **'Ended on {date}. No interest is left.'**
  String endedPayout(String date);

  /// Payout box: coupon 0
  ///
  /// In en, this message translates to:
  /// **'This bond pays no interest.'**
  String get noInterest;

  /// Payout box without facts
  ///
  /// In en, this message translates to:
  /// **'Months left and next interest show here, when Payout Cycle and Maturity Date are filled in.'**
  String get payoutLater;

  /// Payout box: a bond without an end date
  ///
  /// In en, this message translates to:
  /// **'Interest every month'**
  String get interestMonthly;

  /// Payout box: a bond without an end date
  ///
  /// In en, this message translates to:
  /// **'Interest every 3 months'**
  String get interestQuarterly;

  /// Payout box: a bond without an end date
  ///
  /// In en, this message translates to:
  /// **'Interest every 6 months'**
  String get interestHalfYearly;

  /// Payout box: a bond without an end date
  ///
  /// In en, this message translates to:
  /// **'Interest every year'**
  String get interestAnnual;

  /// Risk sign
  ///
  /// In en, this message translates to:
  /// **'Can end early'**
  String get earlyEnd;

  /// Risk sign
  ///
  /// In en, this message translates to:
  /// **'The company may pay back from {date}. Then your interest stops.'**
  String earlyEndFrom(String date);

  /// Risk sign, no date known
  ///
  /// In en, this message translates to:
  /// **'The company may pay back before the end. Then your interest stops.'**
  String get earlyEndNote;

  /// Risk line
  ///
  /// In en, this message translates to:
  /// **'Paid last'**
  String get paidLast;

  /// Risk sign
  ///
  /// In en, this message translates to:
  /// **'Paid last if the company fails'**
  String get paidLastTitle;

  /// Risk sign
  ///
  /// In en, this message translates to:
  /// **'This bond is subordinated: other lenders get their money first.'**
  String get subordinatedNote;

  /// Risk sign
  ///
  /// In en, this message translates to:
  /// **'This bond is perpetual: other lenders get their money first.'**
  String get perpetualNote;

  /// Box
  ///
  /// In en, this message translates to:
  /// **'Liquidity'**
  String get liquidity;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'Liquid'**
  String get gradeLiquid;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'Active'**
  String get gradeActive;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'Thin'**
  String get gradeThin;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'No trades'**
  String get gradeNoTrades;

  /// Liquidity: tag
  ///
  /// In en, this message translates to:
  /// **'{traded} of {all} days'**
  String daysOf(int traded, int all);

  /// Liquidity before the first reading
  ///
  /// In en, this message translates to:
  /// **'Not checked yet'**
  String get notChecked;

  /// Liquidity before the first reading
  ///
  /// In en, this message translates to:
  /// **'Tap Fetch or Sync to check it.'**
  String get checkBySync;

  /// Liquidity while NSE is read
  ///
  /// In en, this message translates to:
  /// **'Reading NSE: {known} of {all} days'**
  String readingNse(int known, int all);

  /// Liquidity in the form while NSE is read
  ///
  /// In en, this message translates to:
  /// **'You can save the bond now. This box fills itself.'**
  String get readingSave;

  /// Liquidity in Details while NSE is read
  ///
  /// In en, this message translates to:
  /// **'This box fills itself.'**
  String get readingSaved;

  /// Liquidity after a stop
  ///
  /// In en, this message translates to:
  /// **'Tap Fetch or Sync to go on.'**
  String get goOnReading;

  /// Liquidity after a stop
  ///
  /// In en, this message translates to:
  /// **'{known} of {all} days read'**
  String daysRead(int known, int all);

  /// Liquidity: under the box
  ///
  /// In en, this message translates to:
  /// **'Last trade: {date}. {meaning}'**
  String lastTrade(String date, String meaning);

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'Easy to sell early.'**
  String get meansLiquid;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'You can usually sell it early.'**
  String get meansActive;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'Hard to sell early.'**
  String get meansThin;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'No trade on NSE. You may have to keep it until the end.'**
  String get noTradesNote;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'Volume in 30 days:'**
  String get volumeIn;

  /// Liquidity
  ///
  /// In en, this message translates to:
  /// **'{bonds} · {value} · {trades}'**
  String volumeText(String bonds, String value, String trades);

  /// A number of bonds
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 bond} other{{shown} bonds}}'**
  String bondsCount(int count, String shown);

  /// A number of trades
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 trade} other{{shown} trades}}'**
  String tradesCount(int count, String shown);

  /// Window after More
  ///
  /// In en, this message translates to:
  /// **'Liquidity: can you sell it early?'**
  String get liquidityTitle;

  /// Read aloud: the button More
  ///
  /// In en, this message translates to:
  /// **'More about liquidity'**
  String get moreLiquidity;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'{traded} of the last {all} trading days'**
  String daysOfLast(int traded, int all);

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Last trade'**
  String get lastTradeRow;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Last price'**
  String get lastPrice;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Bonds traded'**
  String get bondsTraded;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Value'**
  String get tradedValue;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Number of trades'**
  String get numberOfTrades;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'On a day with trades'**
  String get onTradedDay;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'about {bonds}'**
  String aboutBonds(String bonds);

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'None in this time'**
  String get noneInTime;

  /// Planned Quantity is not more than an average day with trades
  ///
  /// In en, this message translates to:
  /// **'Small quantity for this bond'**
  String get planSmallTitle;

  /// Under Planned Quantity in Details, and in the window Liquidity
  ///
  /// In en, this message translates to:
  /// **'You plan to buy {plan}. This bond was traded on {days} of the last {all} days. Average: {average} a day.'**
  String planSmall(String plan, int days, int all, String average);

  /// Planned Quantity is more than an average day with trades
  ///
  /// In en, this message translates to:
  /// **'Large quantity for this bond'**
  String get planLargeTitle;

  /// Under Planned Quantity in Details, and in the window Liquidity
  ///
  /// In en, this message translates to:
  /// **'You plan to buy {plan}. This bond was traded on {days} of the last {all} days. Average: only {average} a day. Selling early can take many days.'**
  String planLarge(String plan, int days, int all, String average);

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Latest days with trades'**
  String get latestDays;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Day'**
  String get dayColumn;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Bonds'**
  String get bondsColumn;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Price'**
  String get priceColumn;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'What it means'**
  String get whatItMeans;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Many people buy and sell this bond. You can usually sell it early. The price can be lower than what you paid.'**
  String get meaningLiquid;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Some people buy and sell this bond. You can usually sell it early, but it can take some days. The price can be lower than what you paid.'**
  String get meaningActive;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Few people buy this bond. Selling early can take long, or the price can be much lower.'**
  String get meaningThin;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'Nobody traded this bond on NSE in this time. You may have to keep it until {date}. Ask your broker if they buy it back.'**
  String meaningNone(String date);

  /// Window Liquidity, no end date
  ///
  /// In en, this message translates to:
  /// **'Nobody traded this bond on NSE in this time. You may have to keep it. Ask your broker if they buy it back.'**
  String get meaningNoneNoDate;

  /// Window Liquidity
  ///
  /// In en, this message translates to:
  /// **'From NSE, {date}. Trades on BSE are not counted.'**
  String fromNse(String date);

  /// Details
  ///
  /// In en, this message translates to:
  /// **'Where the facts come from'**
  String get sourcesTitle;

  /// Read aloud: the button More
  ///
  /// In en, this message translates to:
  /// **'More about where the facts come from'**
  String get moreSources;

  /// Details
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 website} other{{count} websites}} · last fetched {date}'**
  String sourcesLine(int count, String date);

  /// Window of the websites
  ///
  /// In en, this message translates to:
  /// **'Last fetched: {date}'**
  String lastFetched(String date);

  /// Window of the websites
  ///
  /// In en, this message translates to:
  /// **'Rating · {agency}'**
  String ratingOf(String agency);

  /// Window of the websites
  ///
  /// In en, this message translates to:
  /// **'You typed this'**
  String get youTyped;

  /// Window of the websites
  ///
  /// In en, this message translates to:
  /// **'{website}: {value}'**
  String siteTells(String website, String value);

  /// Window of the websites
  ///
  /// In en, this message translates to:
  /// **'older, from {date}'**
  String olderFrom(String date);

  /// Details: heading
  ///
  /// In en, this message translates to:
  /// **'Coming soon'**
  String get comingSoonTitle;

  /// Details
  ///
  /// In en, this message translates to:
  /// **'Interest you will get'**
  String get soonInterest;

  /// Details
  ///
  /// In en, this message translates to:
  /// **'Before and after TDS, each payout and year'**
  String get soonInterestHelp;

  /// Details
  ///
  /// In en, this message translates to:
  /// **'Compare brokers'**
  String get soonBrokers;

  /// Details
  ///
  /// In en, this message translates to:
  /// **'Best yield for this ISIN'**
  String get soonBrokersHelp;

  /// Details
  ///
  /// In en, this message translates to:
  /// **'Coupon can change'**
  String get soonCoupon;

  /// Details
  ///
  /// In en, this message translates to:
  /// **'When the interest rate may go up or down'**
  String get soonCouponHelp;

  /// Add form, Fetch failed
  ///
  /// In en, this message translates to:
  /// **'Report a Fetch problem'**
  String get soonReport;

  /// Add form, Fetch failed
  ///
  /// In en, this message translates to:
  /// **'Tell the developer when Fetch fails three times'**
  String get soonReportHelp;

  /// Read aloud: the share sign beside the ISIN
  ///
  /// In en, this message translates to:
  /// **'Share the bond {isin}'**
  String shareOf(String isin);

  /// Share window
  ///
  /// In en, this message translates to:
  /// **'Share this bond'**
  String get shareTitle;

  /// Share window
  ///
  /// In en, this message translates to:
  /// **'This is what the other person gets. Your amounts and your note are never in it.'**
  String get shareHelp;

  /// Share window: button
  ///
  /// In en, this message translates to:
  /// **'Share picture and text'**
  String get shareNow;

  /// Share window
  ///
  /// In en, this message translates to:
  /// **'Sharing did not work. Try again.'**
  String get shareFailed;

  /// Shared bond: a value the owner typed
  ///
  /// In en, this message translates to:
  /// **'typed by the sender'**
  String get typedBySender;

  /// Shared bond
  ///
  /// In en, this message translates to:
  /// **'Broker'**
  String get brokerColumn;

  /// Shared text
  ///
  /// In en, this message translates to:
  /// **'Available at:'**
  String get availableAt;

  /// Shared text
  ///
  /// In en, this message translates to:
  /// **'{broker}: expected yield {yield}'**
  String brokerYield(String broker, String yield);

  /// Shared picture
  ///
  /// In en, this message translates to:
  /// **'Facts can change. Check them before you buy. This is not investment advice.'**
  String get factsCanChange;

  /// Shared text
  ///
  /// In en, this message translates to:
  /// **'Facts of {date}. They can change. Check them before you buy. This is not investment advice.'**
  String factsOf(String date);

  /// Shared picture
  ///
  /// In en, this message translates to:
  /// **'Get the app: {address}'**
  String getTheApp(String address);

  /// Shared text
  ///
  /// In en, this message translates to:
  /// **'DK Bond Alert app: {address}'**
  String appLink(String address);

  /// Shared text
  ///
  /// In en, this message translates to:
  /// **'ISIN: {isin}'**
  String isinLine(String isin);

  /// Read aloud: the arrow
  ///
  /// In en, this message translates to:
  /// **'Back'**
  String get back;

  /// Read aloud: the three dots
  ///
  /// In en, this message translates to:
  /// **'More actions'**
  String get bondMenu;

  /// More about liquidity: heading
  ///
  /// In en, this message translates to:
  /// **'Your plan'**
  String get yourPlan;

  /// Shared picture and text: row
  ///
  /// In en, this message translates to:
  /// **'Coupon'**
  String get coupon;

  /// Shared picture and text: row
  ///
  /// In en, this message translates to:
  /// **'Face Value'**
  String get faceValue;

  /// Card and shared picture: row
  ///
  /// In en, this message translates to:
  /// **'Expected Yield'**
  String get expectedYieldRow;

  /// A rate
  ///
  /// In en, this message translates to:
  /// **'{value}%'**
  String percentValue(String value);

  /// Menu of a bond
  ///
  /// In en, this message translates to:
  /// **'View history'**
  String get viewHistory;

  /// Menu of a bond
  ///
  /// In en, this message translates to:
  /// **'Edit target'**
  String get editTarget;

  /// Menu of a bond
  ///
  /// In en, this message translates to:
  /// **'Remove from Watchlist'**
  String get removeBond;

  /// Remove window
  ///
  /// In en, this message translates to:
  /// **'Remove from Watchlist?'**
  String get removeTitle;

  /// Remove window
  ///
  /// In en, this message translates to:
  /// **'Type the ISIN to confirm'**
  String get removeType;

  /// Remove window
  ///
  /// In en, this message translates to:
  /// **'{count} of 12'**
  String removeCount(int count);

  /// Remove window
  ///
  /// In en, this message translates to:
  /// **'This is not the ISIN of this bond.'**
  String get removeWrong;

  /// Remove window
  ///
  /// In en, this message translates to:
  /// **'This entry and its history are deleted. This cannot be undone. Bonds in your Portfolio are never deleted here.'**
  String get removeNote;

  /// Remove window: button
  ///
  /// In en, this message translates to:
  /// **'Remove'**
  String get remove;

  /// Remove window: button
  ///
  /// In en, this message translates to:
  /// **'Hold 2 seconds to remove'**
  String get removeHold;

  /// Remove window
  ///
  /// In en, this message translates to:
  /// **'Could not remove the bond. Please try again.'**
  String get removeFailed;

  /// Save refused
  ///
  /// In en, this message translates to:
  /// **'You already own a bond of this company. Your core rule: one company, one bond.'**
  String get refusedBought;

  /// Save or Remove refused
  ///
  /// In en, this message translates to:
  /// **'This bond is in your Portfolio. Its values can no longer be changed.'**
  String get refusedLocked;

  /// Portfolio. Tab while the bonds load
  ///
  /// In en, this message translates to:
  /// **'Holdings'**
  String get portfolioTabHoldings;

  /// Portfolio. Tab
  ///
  /// In en, this message translates to:
  /// **'Holdings {count}'**
  String portfolioTabHoldingsCount(int count);

  /// Portfolio. Tab
  ///
  /// In en, this message translates to:
  /// **'Payout Details'**
  String get portfolioTabPayouts;

  /// Portfolio. Chip above the list
  ///
  /// In en, this message translates to:
  /// **'All Holdings'**
  String get portfolioAllHoldings;

  /// Portfolio. State of a bond
  ///
  /// In en, this message translates to:
  /// **'Danger'**
  String get portfolioDanger;

  /// Portfolio. State of a bond
  ///
  /// In en, this message translates to:
  /// **'On-going'**
  String get portfolioOnGoing;

  /// Portfolio. State of a bond
  ///
  /// In en, this message translates to:
  /// **'Maturing'**
  String get portfolioMaturing;

  /// Portfolio. State of a bond
  ///
  /// In en, this message translates to:
  /// **'Matured'**
  String get portfolioMatured;

  /// Portfolio. Chip above the list
  ///
  /// In en, this message translates to:
  /// **'Maturing / Matured'**
  String get portfolioMaturingOrMatured;

  /// Portfolio. A chip with its number of bonds
  ///
  /// In en, this message translates to:
  /// **'{name} {count}'**
  String portfolioChip(String name, int count);

  /// Portfolio. Above the list
  ///
  /// In en, this message translates to:
  /// **'Showing {shown} of {all}'**
  String portfolioShowing(int shown, int all);

  /// Portfolio. Button and window
  ///
  /// In en, this message translates to:
  /// **'Filter'**
  String get portfolioFilter;

  /// Portfolio. Read aloud: button
  ///
  /// In en, this message translates to:
  /// **'Filter, {count} chosen'**
  String portfolioFilterOn(int count);

  /// Portfolio. Button and field
  ///
  /// In en, this message translates to:
  /// **'Search this page'**
  String get portfolioSearchPage;

  /// Portfolio. In the empty search field
  ///
  /// In en, this message translates to:
  /// **'Company, ISIN, broker or goal'**
  String get portfolioSearchHint;

  /// Portfolio. Read aloud: button
  ///
  /// In en, this message translates to:
  /// **'Close search'**
  String get portfolioCloseSearch;

  /// Portfolio. Read aloud: button
  ///
  /// In en, this message translates to:
  /// **'Sort'**
  String get portfolioSort;

  /// Portfolio. After a tap on Sort
  ///
  /// In en, this message translates to:
  /// **'Sort: coming soon'**
  String get portfolioSortSoon;

  /// Portfolio. Filter: button
  ///
  /// In en, this message translates to:
  /// **'Clear all'**
  String get portfolioClearAll;

  /// Portfolio. Read aloud: chip
  ///
  /// In en, this message translates to:
  /// **'Take the filter {name} away'**
  String portfolioTakeAway(String name);

  /// Portfolio. Filter window
  ///
  /// In en, this message translates to:
  /// **'You can choose more than one.'**
  String get portfolioFilterHelp;

  /// Portfolio. Filter window: heading
  ///
  /// In en, this message translates to:
  /// **'State'**
  String get portfolioFilterState;

  /// Portfolio. Filter window: heading
  ///
  /// In en, this message translates to:
  /// **'Payment'**
  String get portfolioFilterPayment;

  /// Portfolio. Filter window: heading
  ///
  /// In en, this message translates to:
  /// **'Payout'**
  String get portfolioFilterPayout;

  /// Portfolio. Filter window: heading
  ///
  /// In en, this message translates to:
  /// **'Goal'**
  String get portfolioFilterGoal;

  /// Portfolio. Filter window: heading
  ///
  /// In en, this message translates to:
  /// **'Broker'**
  String get portfolioFilterBroker;

  /// Portfolio. Filter: a payout is due
  ///
  /// In en, this message translates to:
  /// **'To enter'**
  String get portfolioToEnter;

  /// Portfolio. Filter: no payout is due
  ///
  /// In en, this message translates to:
  /// **'Nothing to enter'**
  String get portfolioNothingToEnter;

  /// Portfolio. Filter: the bond has no goal
  ///
  /// In en, this message translates to:
  /// **'No goal'**
  String get portfolioNoGoal;

  /// Portfolio. Filter: the bond has no broker
  ///
  /// In en, this message translates to:
  /// **'No broker'**
  String get portfolioNoBroker;

  /// Portfolio. Filter window: button
  ///
  /// In en, this message translates to:
  /// **'Show {shown} of {all} bonds'**
  String portfolioShowBonds(int shown, int all);

  /// Portfolio. Empty list
  ///
  /// In en, this message translates to:
  /// **'No bond found'**
  String get portfolioNoneFound;

  /// Portfolio. Empty list
  ///
  /// In en, this message translates to:
  /// **'No bond found for “{query}”'**
  String portfolioNoneFoundFor(String query);

  /// Portfolio. Empty list
  ///
  /// In en, this message translates to:
  /// **'Your search and your filter hide all bonds.'**
  String get portfolioBothHide;

  /// Portfolio. Empty list
  ///
  /// In en, this message translates to:
  /// **'Your filter hides all bonds.'**
  String get portfolioFilterHides;

  /// Portfolio. Empty list
  ///
  /// In en, this message translates to:
  /// **'Check the spelling, or search by ISIN, broker or goal.'**
  String get portfolioCheckSpelling;

  /// Portfolio. Empty list
  ///
  /// In en, this message translates to:
  /// **'No bond has this state now.'**
  String get portfolioNoneInState;

  /// Portfolio. Empty list: button
  ///
  /// In en, this message translates to:
  /// **'Show all bonds'**
  String get portfolioShowAll;

  /// Portfolio. Empty page
  ///
  /// In en, this message translates to:
  /// **'No holdings in your portfolio yet'**
  String get portfolioEmptyTitle;

  /// Portfolio. Empty page
  ///
  /// In en, this message translates to:
  /// **'Add a bond to your Watchlist. After you buy it, move it to your Portfolio.'**
  String get portfolioEmptyText;

  /// Portfolio. Empty page: button
  ///
  /// In en, this message translates to:
  /// **'Go to Watchlist'**
  String get portfolioGoToWatchlist;

  /// Portfolio. The page cannot be read
  ///
  /// In en, this message translates to:
  /// **'Could not load your portfolio'**
  String get portfolioLoadFailed;

  /// Portfolio. Read aloud while the page loads
  ///
  /// In en, this message translates to:
  /// **'Loading'**
  String get portfolioLoading;

  /// Portfolio. One bond cannot be read
  ///
  /// In en, this message translates to:
  /// **'Your data is safe on this phone.'**
  String get portfolioDataSafe;

  /// Portfolio. Top of the page
  ///
  /// In en, this message translates to:
  /// **'Could not sync'**
  String get portfolioSyncFailed;

  /// Portfolio. Top of the page
  ///
  /// In en, this message translates to:
  /// **'The source did not answer. You see the last known facts from {day}.'**
  String portfolioSyncFailedHelp(String day);

  /// Portfolio. Top of the page
  ///
  /// In en, this message translates to:
  /// **'The source did not answer. You see the last known facts.'**
  String get portfolioSyncFailedNoDay;

  /// Portfolio. Read aloud: a card
  ///
  /// In en, this message translates to:
  /// **'Open {company}, {state}'**
  String portfolioOpen(String company, String state);

  /// Portfolio. Read aloud: the copy sign
  ///
  /// In en, this message translates to:
  /// **'Copy company name and ISIN'**
  String get portfolioCopyBoth;

  /// Portfolio. Read aloud: the copy sign
  ///
  /// In en, this message translates to:
  /// **'Copy ISIN'**
  String get portfolioCopyIsin;

  /// Portfolio. After a copy
  ///
  /// In en, this message translates to:
  /// **'Company name and ISIN copied'**
  String get portfolioBothCopied;

  /// Portfolio. After a copy
  ///
  /// In en, this message translates to:
  /// **'ISIN copied'**
  String get portfolioIsinCopied;

  /// Portfolio. After a copy
  ///
  /// In en, this message translates to:
  /// **'Could not copy. Please try again.'**
  String get portfolioCopyFailed;

  /// Portfolio. Card: kind of bond
  ///
  /// In en, this message translates to:
  /// **'Secured NCD'**
  String get portfolioSecuredNcd;

  /// Portfolio. Card: kind of bond
  ///
  /// In en, this message translates to:
  /// **'Secured bond'**
  String get portfolioSecuredBond;

  /// Portfolio. Card: kind of bond
  ///
  /// In en, this message translates to:
  /// **'Unsecured NCD'**
  String get portfolioUnsecuredNcd;

  /// Portfolio. Card: kind of bond
  ///
  /// In en, this message translates to:
  /// **'Unsecured bond'**
  String get portfolioUnsecuredBond;

  /// Portfolio. Card: kind of bond, security not known
  ///
  /// In en, this message translates to:
  /// **'NCD'**
  String get portfolioNcd;

  /// Portfolio. Card: kind of bond, security not known
  ///
  /// In en, this message translates to:
  /// **'bond'**
  String get portfolioBond;

  /// Portfolio. Why a bond is in Danger
  ///
  /// In en, this message translates to:
  /// **'Missed payout'**
  String get portfolioMissedPayout;

  /// Portfolio. Why a bond is in Danger
  ///
  /// In en, this message translates to:
  /// **'Rating lowered'**
  String get portfolioRatingLowered;

  /// Portfolio. Card
  ///
  /// In en, this message translates to:
  /// **'INVESTED'**
  String get portfolioInvestedLabel;

  /// Portfolio. Card
  ///
  /// In en, this message translates to:
  /// **'MISSED PAYOUT'**
  String get portfolioMissedLabel;

  /// Portfolio. Card
  ///
  /// In en, this message translates to:
  /// **'NEXT PAYOUT'**
  String get portfolioNextLabel;

  /// Portfolio. Card
  ///
  /// In en, this message translates to:
  /// **'LAST PAYOUT'**
  String get portfolioLastLabel;

  /// Portfolio. A value nobody told, or that does not exist yet
  ///
  /// In en, this message translates to:
  /// **'—'**
  String get portfolioNotKnown;

  /// Portfolio. A rating with its agency
  ///
  /// In en, this message translates to:
  /// **'{agency} {rating}'**
  String portfolioAgencyRating(String agency, String rating);

  /// Portfolio. Payout Details: heading
  ///
  /// In en, this message translates to:
  /// **'Cashflow Matrix'**
  String get portfolioMatrix;

  /// Portfolio. Number of bonds
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 bond} other{{shown} bonds}}'**
  String portfolioBonds(int count, String shown);

  /// Portfolio. Read aloud: the choice of the year
  ///
  /// In en, this message translates to:
  /// **'Year'**
  String get portfolioYear;

  /// Portfolio. Payout Details: a year
  ///
  /// In en, this message translates to:
  /// **'CY {year}'**
  String portfolioCalendarYear(String year);

  /// Portfolio. Payout Details
  ///
  /// In en, this message translates to:
  /// **'Amounts under Due and Scheduled are expected, after TDS. Tap one to enter what you got.'**
  String get portfolioMatrixHelp;

  /// Portfolio. Payout Details
  ///
  /// In en, this message translates to:
  /// **'Dim: you did not own the bond in this month.'**
  String get portfolioDimHelp;

  /// Portfolio. Payout Details: first column
  ///
  /// In en, this message translates to:
  /// **'Issuer / ISIN'**
  String get portfolioIssuerColumn;

  /// Portfolio. Payout Details: first row
  ///
  /// In en, this message translates to:
  /// **'TOTAL INFLOW'**
  String get portfolioTotalInflow;

  /// Portfolio. Payout Details: under a total
  ///
  /// In en, this message translates to:
  /// **'TDS {amount}'**
  String portfolioTdsOf(String amount);

  /// Portfolio. Payout Details: under a total
  ///
  /// In en, this message translates to:
  /// **'+ {amount} due'**
  String portfolioDueOf(String amount);

  /// Portfolio. Payout Details: a cell
  ///
  /// In en, this message translates to:
  /// **'Due {day}'**
  String portfolioCellDue(String day);

  /// Portfolio. Payout Details: a cell
  ///
  /// In en, this message translates to:
  /// **'Scheduled {day}'**
  String portfolioCellScheduled(String day);

  /// Portfolio. Payout Details: a cell
  ///
  /// In en, this message translates to:
  /// **'✓ {amount}'**
  String portfolioCellPaid(String amount);

  /// Portfolio. Payout Details: a cell
  ///
  /// In en, this message translates to:
  /// **'Bought {day}'**
  String portfolioCellBought(String day);

  /// Portfolio. Payout Details: a cell without a payout
  ///
  /// In en, this message translates to:
  /// **'Bought\n{day}'**
  String portfolioCellBoughtTwoLines(String day);

  /// Portfolio. Payout Details: a cell
  ///
  /// In en, this message translates to:
  /// **'No payout'**
  String get portfolioNoPayout;

  /// Portfolio. The seller got the payout
  ///
  /// In en, this message translates to:
  /// **'Not for me'**
  String get portfolioNotForMe;

  /// Portfolio. Read aloud: a cell
  ///
  /// In en, this message translates to:
  /// **'{company}, {month}'**
  String portfolioCellOf(String company, String month);

  /// Portfolio. Read aloud: a dim cell
  ///
  /// In en, this message translates to:
  /// **'{company}, {month}: not your bond'**
  String portfolioCellNotOwned(String company, String month);

  /// Portfolio. Bond page: button
  ///
  /// In en, this message translates to:
  /// **'Sync this bond'**
  String get portfolioSyncBond;

  /// Portfolio. After Sync this bond
  ///
  /// In en, this message translates to:
  /// **'Synced. Nothing changed.'**
  String get portfolioSynced;

  /// Portfolio. After Sync this bond
  ///
  /// In en, this message translates to:
  /// **'Synced. The facts of this bond changed.'**
  String get portfolioSyncedChanged;

  /// Portfolio. Bond page opened from a goal: top line
  ///
  /// In en, this message translates to:
  /// **'Goal'**
  String get portfolioGoalBack;

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'GOAL'**
  String get portfolioGoalLabel;

  /// Portfolio. Bond page: the goal
  ///
  /// In en, this message translates to:
  /// **'Saved so far {amount}'**
  String portfolioSavedSoFar(String amount);

  /// Portfolio. Bond page: choice of a goal
  ///
  /// In en, this message translates to:
  /// **'Attach to goal…'**
  String get portfolioAttachGoal;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'Once linked, the goal cannot be changed.'**
  String get portfolioLinkOnce;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'No open goal. Create one first, then link it here.'**
  String get portfolioNoOpenGoal;

  /// Portfolio. Bond page: button
  ///
  /// In en, this message translates to:
  /// **'Go to Goals'**
  String get portfolioGoToGoals;

  /// Portfolio. Two goals with the same name
  ///
  /// In en, this message translates to:
  /// **'{name} · {from} to {to}'**
  String portfolioGoalMonths(String name, String from, String to);

  /// Portfolio. Window
  ///
  /// In en, this message translates to:
  /// **'Link {company} to {goal}?'**
  String portfolioLinkAsk(String company, String goal);

  /// Portfolio. Window: button
  ///
  /// In en, this message translates to:
  /// **'Link to goal'**
  String get portfolioLinkYes;

  /// Portfolio. Window: button while it is stored
  ///
  /// In en, this message translates to:
  /// **'Linking…'**
  String get portfolioLinking;

  /// Portfolio. After the link
  ///
  /// In en, this message translates to:
  /// **'Linked to goal'**
  String get portfolioLinked;

  /// Portfolio. Window
  ///
  /// In en, this message translates to:
  /// **'Could not link the goal'**
  String get portfolioLinkFailed;

  /// Portfolio. Window after a failure
  ///
  /// In en, this message translates to:
  /// **'Nothing was changed.'**
  String get portfolioNothingChanged;

  /// Portfolio. Every window that stores
  ///
  /// In en, this message translates to:
  /// **'It cannot be changed later.'**
  String get portfolioNoChangeLater;

  /// Portfolio. State of a goal
  ///
  /// In en, this message translates to:
  /// **'Archived'**
  String get portfolioGoalArchived;

  /// Portfolio. State of a goal
  ///
  /// In en, this message translates to:
  /// **'Completed'**
  String get portfolioGoalCompleted;

  /// Portfolio. State of a goal
  ///
  /// In en, this message translates to:
  /// **'Behind'**
  String get portfolioGoalBehind;

  /// Portfolio. State of a goal
  ///
  /// In en, this message translates to:
  /// **'Due Soon'**
  String get portfolioGoalDueSoon;

  /// Portfolio. State of a goal
  ///
  /// In en, this message translates to:
  /// **'On Track'**
  String get portfolioGoalOnTrack;

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'RETURNS OVERVIEW'**
  String get portfolioReturnsLabel;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'XIRR {percent}'**
  String portfolioXirr(String percent);

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'Invested'**
  String get portfolioInvested;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'Received'**
  String get portfolioReceived;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'{percent}% returned'**
  String portfolioReturned(String percent);

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'Still to get back: {amount}'**
  String portfolioStillToGet(String amount);

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'XIRR is your return per year, from all your amounts and their dates.'**
  String get portfolioXirrHelp;

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'RATING'**
  String get portfolioRatingLabel;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'Not lowered'**
  String get portfolioNotLowered;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Rating now'**
  String get portfolioRatingNow;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Since your purchase'**
  String get portfolioSincePurchase;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'{agency} lowered it'**
  String portfolioLoweredBy(String agency);

  /// Portfolio. Bond page: a lowered rating
  ///
  /// In en, this message translates to:
  /// **'{from} to {to} in {month}'**
  String portfolioFallFromToIn(String from, String to, String month);

  /// Portfolio. Bond page: a lowered rating
  ///
  /// In en, this message translates to:
  /// **'{from} to {to}'**
  String portfolioFallFromTo(String from, String to);

  /// Portfolio. Bond page: a lowered rating
  ///
  /// In en, this message translates to:
  /// **'to {to} in {month}'**
  String portfolioFallToIn(String to, String month);

  /// Portfolio. Bond page: a lowered rating
  ///
  /// In en, this message translates to:
  /// **'to {to}'**
  String portfolioFallTo(String to);

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Other agencies'**
  String get portfolioOtherAgencies;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'No other rating'**
  String get portfolioNoOtherRating;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'A lower rating means more risk for your money.'**
  String get portfolioLowerRisk;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'The rating is as good as on the day you bought, or better.'**
  String get portfolioRatingGood;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'Agencies differ: the lowest rating counts.'**
  String get portfolioAgenciesDiffer;

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'INTEREST YOU WILL GET'**
  String get portfolioInterestLabel;

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'Each payout'**
  String get portfolioEachPayout;

  /// Portfolio. Row
  ///
  /// In en, this message translates to:
  /// **'Interest before TDS'**
  String get portfolioBeforeTds;

  /// Portfolio. Row
  ///
  /// In en, this message translates to:
  /// **'TDS (10% of the interest)'**
  String get portfolioTdsRow;

  /// Portfolio. An amount that is taken away
  ///
  /// In en, this message translates to:
  /// **'− {amount}'**
  String portfolioMinus(String amount);

  /// Portfolio. Row and payment type
  ///
  /// In en, this message translates to:
  /// **'Interest after TDS'**
  String get portfolioAfterTds;

  /// Portfolio. Row
  ///
  /// In en, this message translates to:
  /// **'Principal'**
  String get portfolioPrincipalRow;

  /// Portfolio. Row
  ///
  /// In en, this message translates to:
  /// **'You get, interest and principal'**
  String get portfolioYouGet;

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'Next 12 months'**
  String get portfolioNext12;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Number of payouts'**
  String get portfolioNumberOfPayouts;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Interest after TDS, all together'**
  String get portfolioAllTogether;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'This is only interest. Your principal of {amount} comes back on {day}.'**
  String portfolioOnlyInterest(String amount, String day);

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'This is only interest. This bond has no end date, so your principal of {amount} has no fixed day.'**
  String portfolioOnlyInterestNoEnd(String amount);

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'YOUR PURCHASE'**
  String get portfolioPurchaseLabel;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Purchased Quantity'**
  String get portfolioQuantity;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Invested Amount'**
  String get portfolioInvestedAmount;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Purchase Date'**
  String get portfolioPurchaseDate;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Demat / Broker Ref'**
  String get portfolioBrokerRef;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Broker in the Watchlist'**
  String get portfolioWatchBroker;

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'INSTRUMENT FACTS'**
  String get portfolioFactsLabel;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Listed'**
  String get portfolioListed;

  /// Portfolio. Bond page: the bond is listed
  ///
  /// In en, this message translates to:
  /// **'NSE / BSE'**
  String get portfolioOnExchanges;

  /// Portfolio. Bond page: credit day
  ///
  /// In en, this message translates to:
  /// **'{day}st'**
  String portfolioDaySt(int day);

  /// Portfolio. Bond page: credit day
  ///
  /// In en, this message translates to:
  /// **'{day}nd'**
  String portfolioDayNd(int day);

  /// Portfolio. Bond page: credit day
  ///
  /// In en, this message translates to:
  /// **'{day}rd'**
  String portfolioDayRd(int day);

  /// Portfolio. Bond page: credit day
  ///
  /// In en, this message translates to:
  /// **'{day}th'**
  String portfolioDayTh(int day);

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'No end date'**
  String get portfolioNoEndDate;

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Months left'**
  String get portfolioMonthsLeft;

  /// Portfolio. Time to the end date
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 month} other{{count} months}}'**
  String portfolioMonths(int count);

  /// Portfolio. Time to the end date
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 day} other{{count} days}}'**
  String portfolioDays(int count);

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Payouts received'**
  String get portfolioPayoutsReceived;

  /// Portfolio. Payouts received, of all
  ///
  /// In en, this message translates to:
  /// **'{count} of {all}'**
  String portfolioCountOf(int count, int all);

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Payouts due'**
  String get portfolioPayoutsDue;

  /// Portfolio. Payouts due: one
  ///
  /// In en, this message translates to:
  /// **'1 · {day}'**
  String portfolioOneDue(String day);

  /// Portfolio. Payouts due: more than one
  ///
  /// In en, this message translates to:
  /// **'{count} since {day}'**
  String portfolioManyDue(int count, String day);

  /// Portfolio. Bond page: row
  ///
  /// In en, this message translates to:
  /// **'Pending payouts'**
  String get portfolioPending;

  /// Portfolio. Bond page: heading
  ///
  /// In en, this message translates to:
  /// **'PAYMENTS'**
  String get portfolioPaymentsLabel;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'Scheduled first, then the latest payment, then the older ones. Tap a line to open the payment. Amounts under Scheduled are expected, after TDS.'**
  String get portfolioPaymentsHelp;

  /// Portfolio. A payout that is still to come
  ///
  /// In en, this message translates to:
  /// **'Scheduled'**
  String get portfolioScheduled;

  /// Portfolio. A payout that is missing
  ///
  /// In en, this message translates to:
  /// **'Due'**
  String get portfolioDue;

  /// Portfolio. The newest payment
  ///
  /// In en, this message translates to:
  /// **'Latest'**
  String get portfolioLatest;

  /// Portfolio. A payment in the list
  ///
  /// In en, this message translates to:
  /// **'Paid {amount}'**
  String portfolioPaid(String amount);

  /// Portfolio. A payout that is missing
  ///
  /// In en, this message translates to:
  /// **'Enter payment'**
  String get portfolioEnterPayment;

  /// Portfolio. Bond page
  ///
  /// In en, this message translates to:
  /// **'No payout is planned for this bond. Tap \"Sync this bond\" to look again.'**
  String get portfolioNothingPlanned;

  /// Portfolio. Bond page: button
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{Show 1 older payment} other{Show {count} older payments}}'**
  String portfolioShowOlder(int count);

  /// Portfolio. Payment sheet, from Payout Details
  ///
  /// In en, this message translates to:
  /// **'Cell selected:'**
  String get portfolioCellSelected;

  /// Portfolio. Payment sheet, from the bond page
  ///
  /// In en, this message translates to:
  /// **'Payment:'**
  String get portfolioPaymentOpened;

  /// Portfolio. Payment sheet: top line
  ///
  /// In en, this message translates to:
  /// **'{company} · {month}'**
  String portfolioCompanyMonth(String company, String month);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Payment · {month}'**
  String portfolioPaymentTitle(String month);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Edit Payment · {month}'**
  String portfolioEditTitle(String month);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Expected payout · {month}'**
  String portfolioExpectedTitle(String month);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'No payout in {month}'**
  String portfolioNoPayoutIn(String month);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Could not load this payment'**
  String get portfolioPaymentFailed;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Saved. It cannot be changed.'**
  String get portfolioSavedNoChange;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Saved. A saved payment cannot be changed.'**
  String get portfolioPaymentNoChange;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'You bought this bond on {bought}. The payout of {day} went to the seller. It counts as ₹ 0, and the bond is not in Danger because of it.'**
  String portfolioSellerGotIt(String bought, String day);

  /// Portfolio. Payment sheet: row
  ///
  /// In en, this message translates to:
  /// **'Amount received'**
  String get portfolioAmountReceived;

  /// Portfolio. Payment sheet: row and field
  ///
  /// In en, this message translates to:
  /// **'Payment type'**
  String get portfolioPaymentType;

  /// Portfolio. Payment sheet: row
  ///
  /// In en, this message translates to:
  /// **'TDS'**
  String get portfolioTds;

  /// Portfolio. Payment sheet: row
  ///
  /// In en, this message translates to:
  /// **'Total before TDS'**
  String get portfolioTotalBeforeTds;

  /// Portfolio. Payment sheet: row and field
  ///
  /// In en, this message translates to:
  /// **'Credit Date'**
  String get portfolioCreditDate;

  /// Portfolio. Payment sheet: row and field
  ///
  /// In en, this message translates to:
  /// **'Remarks'**
  String get portfolioRemarks;

  /// Portfolio. Payment sheet: row and field
  ///
  /// In en, this message translates to:
  /// **'Note'**
  String get portfolioNote;

  /// Portfolio. Payment sheet: row and field
  ///
  /// In en, this message translates to:
  /// **'Exit Date'**
  String get portfolioExitDate;

  /// Portfolio. Payment sheet: row and field
  ///
  /// In en, this message translates to:
  /// **'Liquidation Proceeds'**
  String get portfolioProceeds;

  /// Portfolio. Payment sheet: row and field
  ///
  /// In en, this message translates to:
  /// **'Exit reason'**
  String get portfolioExitReason;

  /// Portfolio. Payment sheet: row and field
  ///
  /// In en, this message translates to:
  /// **'Exit Remark'**
  String get portfolioExitRemark;

  /// Portfolio. Payment sheet, later part
  ///
  /// In en, this message translates to:
  /// **'Correct a payment'**
  String get portfolioCorrect;

  /// Portfolio. Payment sheet, later part
  ///
  /// In en, this message translates to:
  /// **'The old value stays in the history'**
  String get portfolioCorrectHelp;

  /// Portfolio. Month without a payout
  ///
  /// In en, this message translates to:
  /// **'This bond pays every month.'**
  String get portfolioPaysMonthly;

  /// Portfolio. Month without a payout
  ///
  /// In en, this message translates to:
  /// **'This bond pays every 3 months.'**
  String get portfolioPaysQuarterly;

  /// Portfolio. Month without a payout
  ///
  /// In en, this message translates to:
  /// **'This bond pays every 6 months.'**
  String get portfolioPaysHalfYearly;

  /// Portfolio. Month without a payout
  ///
  /// In en, this message translates to:
  /// **'This bond pays once a year.'**
  String get portfolioPaysAnnual;

  /// Portfolio. Month without a payout
  ///
  /// In en, this message translates to:
  /// **'This bond pays only at the end.'**
  String get portfolioPaysAtEnd;

  /// Portfolio. Month without a payout
  ///
  /// In en, this message translates to:
  /// **'NEXT PAYOUT AFTER THIS MONTH'**
  String get portfolioNextAfter;

  /// Portfolio. Month without a payout
  ///
  /// In en, this message translates to:
  /// **'After TDS.'**
  String get portfolioAfterTdsNote;

  /// Portfolio. Month without a payout
  ///
  /// In en, this message translates to:
  /// **'No later payout.'**
  String get portfolioNoLater;

  /// Portfolio. Month without a payout: button
  ///
  /// In en, this message translates to:
  /// **'Enter the payment of {month}'**
  String portfolioEnterOf(String month);

  /// Portfolio. Payment sheet: button
  ///
  /// In en, this message translates to:
  /// **'The bond ended early'**
  String get portfolioEndedEarly;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Cycle {number} · Scheduled {day}'**
  String portfolioCycleScheduled(int number, String day);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Cycle {number} · Scheduled Gross {gross} · Expected Net {net}'**
  String portfolioCycleAmounts(int number, String gross, String net);

  /// Portfolio. Payment sheet of a payout that is Due: the bold begin of the hint
  ///
  /// In en, this message translates to:
  /// **'No money this month?'**
  String get portfolioEarlyHintTitle;

  /// Portfolio. Payment sheet of a payout that is Due: behind portfolioEarlyHintTitle
  ///
  /// In en, this message translates to:
  /// **'It may have come early. Check last month in your bank, and enter that day as Credit Date.'**
  String get portfolioEarlyHint;

  /// Portfolio. Payment sheet, early exit
  ///
  /// In en, this message translates to:
  /// **'{amount} principal'**
  String portfolioPrincipalOf(String amount);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'The bank can pay a few rupees more or less.'**
  String get portfolioFewRupees;

  /// Portfolio. Payment sheet: button
  ///
  /// In en, this message translates to:
  /// **'I already got this payment'**
  String get portfolioAlreadyGot;

  /// Portfolio. Payment sheet: heading
  ///
  /// In en, this message translates to:
  /// **'EARLY EXIT'**
  String get portfolioExitBand;

  /// Portfolio. Payment sheet: heading
  ///
  /// In en, this message translates to:
  /// **'PAYMENT'**
  String get portfolioPaymentBand;

  /// Portfolio. Payment sheet: heading
  ///
  /// In en, this message translates to:
  /// **'NOTE'**
  String get portfolioNoteBand;

  /// Portfolio. Payment sheet: field
  ///
  /// In en, this message translates to:
  /// **'Amount you see in bank'**
  String get portfolioAmountInBank;

  /// Portfolio. Payment sheet: field
  ///
  /// In en, this message translates to:
  /// **'e.g. 720'**
  String get portfolioAmountHint;

  /// Portfolio. Payment sheet: field
  ///
  /// In en, this message translates to:
  /// **'e.g. 98,500'**
  String get portfolioProceedsHint;

  /// Portfolio. Payment sheet: field
  ///
  /// In en, this message translates to:
  /// **'Choose, e.g. 15 Dec 2026'**
  String get portfolioDayHint;

  /// Portfolio. Payment sheet: field
  ///
  /// In en, this message translates to:
  /// **'Why did the bond end early?'**
  String get portfolioExitRemarkHint;

  /// Portfolio. Payment sheet: suggestion
  ///
  /// In en, this message translates to:
  /// **'After TDS {amount}'**
  String portfolioSuggestNet(String amount);

  /// Portfolio. Payment sheet: suggestion
  ///
  /// In en, this message translates to:
  /// **'Without TDS {amount}'**
  String portfolioSuggestGross(String amount);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Tap a suggestion, or type the amount of your bank statement.'**
  String get portfolioSuggestHelp;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'This is the first payout after your purchase. It can be smaller than expected.'**
  String get portfolioFirstSmaller;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'10% of the interest, or none'**
  String get portfolioTdsHelp;

  /// Portfolio. Payment sheet: button
  ///
  /// In en, this message translates to:
  /// **'10%'**
  String get portfolioTdsOn;

  /// Portfolio. Payment sheet: button
  ///
  /// In en, this message translates to:
  /// **'0%'**
  String get portfolioTdsOff;

  /// Portfolio. Payment type
  ///
  /// In en, this message translates to:
  /// **'Gross interest'**
  String get portfolioTypeGross;

  /// Portfolio. Payment type
  ///
  /// In en, this message translates to:
  /// **'Interest + Principal'**
  String get portfolioTypeBoth;

  /// Portfolio. Payment type
  ///
  /// In en, this message translates to:
  /// **'Principal only'**
  String get portfolioTypePrincipal;

  /// Portfolio. Payment type
  ///
  /// In en, this message translates to:
  /// **'Maturity redemption'**
  String get portfolioTypeMaturity;

  /// Portfolio. Payment type
  ///
  /// In en, this message translates to:
  /// **'Early exit'**
  String get portfolioTypeExit;

  /// Portfolio. Payment type with its planned amount
  ///
  /// In en, this message translates to:
  /// **'{type}  {amount}'**
  String portfolioTypeAmount(String type, String amount);

  /// Portfolio. Payment type
  ///
  /// In en, this message translates to:
  /// **'Your choice'**
  String get portfolioYourChoice;

  /// Portfolio. Payment type
  ///
  /// In en, this message translates to:
  /// **'Matched from amount'**
  String get portfolioMatched;

  /// Portfolio. Payment type
  ///
  /// In en, this message translates to:
  /// **'No match, please choose'**
  String get portfolioNoMatch;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'Enter the amount first.'**
  String get portfolioEnterFirst;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'Enter the amount in numbers, more than 0.'**
  String get portfolioEnterNumber;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'There is no principal in this amount, only the interest. Choose \"Interest after TDS\" or \"Gross interest\".'**
  String get portfolioNoPrincipalIn;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'This is more than the principal of this bond, {amount}. Check the amount or choose another payment type.'**
  String portfolioTooHigh(String amount);

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'This amount is smaller than the principal {amount}. Did the bank pay only a part? Choose \"Interest + Principal\".'**
  String portfolioBelowPrincipal(String amount);

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'This amount is smaller than the interest {amount}. Check the amount or choose another payment type.'**
  String portfolioBelowInterest(String amount);

  /// Portfolio. Breakdown: heading
  ///
  /// In en, this message translates to:
  /// **'BREAKDOWN'**
  String get portfolioBreakdown;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'Principal was not planned'**
  String get portfolioNotPlanned;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'Reconciled'**
  String get portfolioReconciled;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'{amount} more than planned'**
  String portfolioMorePlanned(String amount);

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'{amount} less than planned'**
  String portfolioLessPlanned(String amount);

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'Interest'**
  String get portfolioPartInterest;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'TDS (10%)'**
  String get portfolioPartTds;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'Total'**
  String get portfolioPartTotal;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'TDS applies to interest only, never on principal.'**
  String get portfolioTdsOnly;

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'Interest: {amount} more than planned.'**
  String portfolioInterestMore(String amount);

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'Interest: {amount} less than planned.'**
  String portfolioInterestLess(String amount);

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'This bond pays its principal back on {day}. Did it end early? Then choose \"Early exit\".'**
  String portfolioPaysBackOn(String day);

  /// Portfolio. Breakdown
  ///
  /// In en, this message translates to:
  /// **'This bond pays its principal back on no fixed day. Did it end early? Then choose \"Early exit\".'**
  String get portfolioPaysBackNoDay;

  /// Portfolio. Beside Credit Date
  ///
  /// In en, this message translates to:
  /// **'Scheduled {day}'**
  String portfolioScheduledOn(String day);

  /// Portfolio. Beside Credit Date
  ///
  /// In en, this message translates to:
  /// **'Scheduled {day} · on the day'**
  String portfolioOnTheDay(String day);

  /// Portfolio. Beside Credit Date
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{Scheduled {day} · 1 day late} other{Scheduled {day} · {count} days late}}'**
  String portfolioDaysLate(int count, String day);

  /// Portfolio. Beside Credit Date
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{Scheduled {day} · 1 day early} other{Scheduled {day} · {count} days early}}'**
  String portfolioDaysEarly(int count, String day);

  /// Portfolio. Remark
  ///
  /// In en, this message translates to:
  /// **'On time'**
  String get portfolioOnTime;

  /// Portfolio. Remark
  ///
  /// In en, this message translates to:
  /// **'Late — bank holiday'**
  String get portfolioLateHoliday;

  /// Portfolio. Remark
  ///
  /// In en, this message translates to:
  /// **'Late — other'**
  String get portfolioLateOther;

  /// Portfolio. Remark
  ///
  /// In en, this message translates to:
  /// **'TDS adjusted'**
  String get portfolioTdsAdjusted;

  /// Portfolio. Remark and exit reason
  ///
  /// In en, this message translates to:
  /// **'Other'**
  String get portfolioOther;

  /// Portfolio. Exit reason
  ///
  /// In en, this message translates to:
  /// **'Secondary Market Sale'**
  String get portfolioMarketSale;

  /// Portfolio. Exit reason
  ///
  /// In en, this message translates to:
  /// **'Issuer Call Option'**
  String get portfolioIssuerCall;

  /// Portfolio. Exit reason
  ///
  /// In en, this message translates to:
  /// **'Put Exercised'**
  String get portfolioPutExercised;

  /// Portfolio. A chosen chip
  ///
  /// In en, this message translates to:
  /// **'✓ {name}'**
  String portfolioChosen(String name);

  /// Portfolio. Payment sheet, early exit
  ///
  /// In en, this message translates to:
  /// **'After this the bond is finished. Later planned payouts go away. The company is free for a new bond.'**
  String get portfolioExitHelp;

  /// Portfolio. Letters in a field
  ///
  /// In en, this message translates to:
  /// **'{count}/{max}'**
  String portfolioLength(int count, int max);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 detail still needed, {wrong} to correct} other{{count} details still needed, {wrong} to correct}}'**
  String portfolioNeededAndWrong(int count, int wrong);

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Please check the marked fields'**
  String get portfolioCheckMarked;

  /// Portfolio. Under an amount
  ///
  /// In en, this message translates to:
  /// **'{name}: use only numbers and a point, for example 2,00,000.'**
  String portfolioNotNumber(String name);

  /// Portfolio. Under an amount
  ///
  /// In en, this message translates to:
  /// **'{name}: enter more than 0.'**
  String portfolioNotAboveZero(String name);

  /// Portfolio. Under an amount
  ///
  /// In en, this message translates to:
  /// **'{name}: use at most 2 decimals, for example 1,500.50.'**
  String portfolioTwoDecimals(String name);

  /// Portfolio. Under an amount
  ///
  /// In en, this message translates to:
  /// **'{name}: too large. Check it.'**
  String portfolioTooLarge(String name);

  /// Portfolio. First word of a message
  ///
  /// In en, this message translates to:
  /// **'Amount'**
  String get portfolioAmount;

  /// Portfolio. Under a day
  ///
  /// In en, this message translates to:
  /// **'{name}: this day is in the future.'**
  String portfolioInFuture(String name);

  /// Portfolio. Under a day
  ///
  /// In en, this message translates to:
  /// **'{name}: enter {day}, the day of your purchase, or a later day.'**
  String portfolioBeforePurchase(String name, String day);

  /// The exit day lies before a saved payment
  ///
  /// In en, this message translates to:
  /// **'{name}: a later payment is saved already. Choose a later day.'**
  String portfolioBeforeSaved(String name);

  /// Another payment type would leave the bond open
  ///
  /// In en, this message translates to:
  /// **'The full principal came with the last payout. Choose \"Maturity redemption\".'**
  String get portfolioOnlyMaturity;

  /// The engine refused a value, and the app has no words for the reason
  ///
  /// In en, this message translates to:
  /// **'{name}: this value does not fit. Check it.'**
  String portfolioDoesNotFit(String name);

  /// Portfolio. Payment sheet: button
  ///
  /// In en, this message translates to:
  /// **'Save payment'**
  String get portfolioSavePayment;

  /// Portfolio. Window: button while it is stored
  ///
  /// In en, this message translates to:
  /// **'Saving…'**
  String get portfolioSaving;

  /// Portfolio. Window
  ///
  /// In en, this message translates to:
  /// **'Save {amount} for {month}?'**
  String portfolioSaveAsk(String amount, String month);

  /// Portfolio. After a save
  ///
  /// In en, this message translates to:
  /// **'Payment saved'**
  String get portfolioPaymentSaved;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Could not save the payment'**
  String get portfolioSaveFailed;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Your typed values are still here. Nothing was cleared.'**
  String get portfolioSaveFailedHelp;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'Nothing in your bank?'**
  String get portfolioNothingInBank;

  /// Portfolio. Payment sheet
  ///
  /// In en, this message translates to:
  /// **'You bought on {day}. Just before a payout, the seller can still get it.'**
  String portfolioSellerCanGet(String day);

  /// Portfolio. Payment sheet: button
  ///
  /// In en, this message translates to:
  /// **'Not for me, the seller got it'**
  String get portfolioNotForMeButton;

  /// Portfolio. Window
  ///
  /// In en, this message translates to:
  /// **'Not for me: payout of {month}?'**
  String portfolioNotForMeAsk(String month);

  /// Portfolio. Window
  ///
  /// In en, this message translates to:
  /// **'The seller got this payout. It counts as ₹ 0 for you.'**
  String get portfolioNotForMeHelp;

  /// Portfolio. Window: button
  ///
  /// In en, this message translates to:
  /// **'Save as Not for me'**
  String get portfolioNotForMeYes;

  /// Portfolio. After a save
  ///
  /// In en, this message translates to:
  /// **'Saved: Not for me'**
  String get portfolioNotForMeSaved;

  /// Goals, list: first tab while the list loads or failed
  ///
  /// In en, this message translates to:
  /// **'GOALS'**
  String get goalTabList;

  /// Goals, list: first tab
  ///
  /// In en, this message translates to:
  /// **'GOALS ({count})'**
  String goalTabListCount(int count);

  /// Goals, list: second tab while the list loads or failed
  ///
  /// In en, this message translates to:
  /// **'FORM'**
  String get goalTabForm;

  /// Goals, list: second tab; 1 when something is typed in the new goal
  ///
  /// In en, this message translates to:
  /// **'FORM ({count})'**
  String goalTabFormCount(int count);

  /// State of a goal
  ///
  /// In en, this message translates to:
  /// **'Behind'**
  String get goalBehind;

  /// State of a goal
  ///
  /// In en, this message translates to:
  /// **'Due Soon'**
  String get goalDueSoon;

  /// State of a goal
  ///
  /// In en, this message translates to:
  /// **'On Track'**
  String get goalOnTrack;

  /// State of a goal
  ///
  /// In en, this message translates to:
  /// **'Completed'**
  String get goalCompleted;

  /// State of a goal
  ///
  /// In en, this message translates to:
  /// **'Archived'**
  String get goalArchivedState;

  /// First and last month of a goal: Nov 2026 to Dec 2027
  ///
  /// In en, this message translates to:
  /// **'{from} to {to}'**
  String goalMonths(String from, String to);

  /// Goals, list: the months of a goal and the months left
  ///
  /// In en, this message translates to:
  /// **'{months} · {left}'**
  String goalMonthsLeft(String months, String left);

  /// Card of a goal and goal page
  ///
  /// In en, this message translates to:
  /// **'SAVED SO FAR'**
  String get goalSaved;

  /// Card of a goal and goal page
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 month missed} other{{count} months missed}}'**
  String goalMissedCount(int count);

  /// Card of a goal: months that reached their target
  ///
  /// In en, this message translates to:
  /// **'{done}/{all} months ✓'**
  String goalMet(int done, int all);

  /// Card of a goal
  ///
  /// In en, this message translates to:
  /// **'{amount} a month'**
  String goalMonthly(String amount);

  /// Goals, read aloud: the rail
  ///
  /// In en, this message translates to:
  /// **'Progress'**
  String get goalProgress;

  /// Goals, read aloud: the grey cards
  ///
  /// In en, this message translates to:
  /// **'Loading your goals'**
  String get goalLoading;

  /// Goals, list
  ///
  /// In en, this message translates to:
  /// **'Could not load your goals'**
  String get goalListFailed;

  /// Goals, list
  ///
  /// In en, this message translates to:
  /// **'Your goals are safe on this phone.'**
  String get goalListFailedHelp;

  /// Goals, list, no goal yet: first tile
  ///
  /// In en, this message translates to:
  /// **'MONTHS'**
  String get goalEmptyMonths;

  /// Goals, list, no goal yet: first tile
  ///
  /// In en, this message translates to:
  /// **'0/12'**
  String get goalEmptyMonthsValue;

  /// Goals, list, no goal yet: second tile
  ///
  /// In en, this message translates to:
  /// **'SAVED'**
  String get goalEmptySaved;

  /// Goals, list, no goal yet: third tile
  ///
  /// In en, this message translates to:
  /// **'ON TRACK'**
  String get goalEmptyOnTrack;

  /// Goals, list, no goal yet
  ///
  /// In en, this message translates to:
  /// **'No goals yet'**
  String get goalEmptyTitle;

  /// Goals, list, no goal yet
  ///
  /// In en, this message translates to:
  /// **'Set a savings or investment goal and track it with linked bond payouts.'**
  String get goalEmptyText;

  /// Goals, list, no goal yet: button
  ///
  /// In en, this message translates to:
  /// **'+ Create first goal'**
  String get goalCreateFirst;

  /// Goals, form: title
  ///
  /// In en, this message translates to:
  /// **'New Goal'**
  String get goalNew;

  /// Goals, form: title, and row of the menu
  ///
  /// In en, this message translates to:
  /// **'Edit goal'**
  String get goalEdit;

  /// Goals, form: title of the card
  ///
  /// In en, this message translates to:
  /// **'YOUR GOAL'**
  String get goalFormBand;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Goal name'**
  String get goalName;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'e.g. Emergency Fund'**
  String get goalNameHint;

  /// Goals, form: a pasted name was too long
  ///
  /// In en, this message translates to:
  /// **'Too long. Only {most} characters fit, the rest was cut. Please check the end.'**
  String goalNameCut(int most);

  /// Goals, form: letters typed
  ///
  /// In en, this message translates to:
  /// **'{count}/{most}'**
  String goalNameCount(int count, int most);

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Start date'**
  String get goalStart;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'End date'**
  String get goalEnd;

  /// Goals, form: nothing chosen; head of the table
  ///
  /// In en, this message translates to:
  /// **'Month'**
  String get goalMonth;

  /// Goals, form: nothing chosen
  ///
  /// In en, this message translates to:
  /// **'Year'**
  String get goalYear;

  /// Goals, read aloud: the month of a date
  ///
  /// In en, this message translates to:
  /// **'{box}, month'**
  String goalMonthOf(String box);

  /// Goals, read aloud: the year of a date
  ///
  /// In en, this message translates to:
  /// **'{box}, year'**
  String goalYearOf(String box);

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Amount monthly'**
  String get goalAmount;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'e.g. 10,000'**
  String get goalAmountHint;

  /// Goals, form: the box in the list of what is missing
  ///
  /// In en, this message translates to:
  /// **'Amount'**
  String get goalAmountShort;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Total months'**
  String get goalTotalMonths;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'{count} ({months})'**
  String goalTotalMonthsValue(int count, String months);

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Target amount'**
  String get goalTarget;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'{amount} (Amount × months)'**
  String goalTargetValue(String amount);

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Both calculated automatically. Nothing else to fill.'**
  String get goalAutomatic;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'End date: choose a month after the start date.'**
  String get goalEndBeforeStart;

  /// Goals, form: something is missing and something is wrong
  ///
  /// In en, this message translates to:
  /// **'{needed}, {wrong} to correct'**
  String goalNeededAndWrong(String needed, int wrong);

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Please check the marked fields'**
  String get goalCheckFields;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'You already have this goal, with the same name and dates.'**
  String get goalSame;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Change the name or a date.'**
  String get goalSameHelp;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Could not save the goal'**
  String get goalNotSaved;

  /// Goals, form
  ///
  /// In en, this message translates to:
  /// **'Your typed values are still here. Nothing was cleared.'**
  String get goalNotSavedHelp;

  /// Goals, form: button
  ///
  /// In en, this message translates to:
  /// **'Save goal'**
  String get goalSave;

  /// Goals, form: button
  ///
  /// In en, this message translates to:
  /// **'Save changes'**
  String get goalSaveChanges;

  /// Goals, form: button while it saves
  ///
  /// In en, this message translates to:
  /// **'Saving…'**
  String get goalSaving;

  /// Goals, form: line after the save
  ///
  /// In en, this message translates to:
  /// **'Goal saved'**
  String get goalWasSaved;

  /// Goals, form: line after the save
  ///
  /// In en, this message translates to:
  /// **'Goal changed'**
  String get goalWasChanged;

  /// Goals, form: line after the save, on the way from Move to Portfolio
  ///
  /// In en, this message translates to:
  /// **'Goal saved and chosen for your move'**
  String get goalSavedForMove;

  /// All goal pages, on the way from Move to Portfolio
  ///
  /// In en, this message translates to:
  /// **'Your move is waiting'**
  String get goalMoveWaits;

  /// All goal pages, on the way from Move to Portfolio: button
  ///
  /// In en, this message translates to:
  /// **'← Back to Move to Portfolio'**
  String get goalBackToMove;

  /// Goal page: title while it loads or failed
  ///
  /// In en, this message translates to:
  /// **'Goal'**
  String get goalTitle;

  /// Goal page
  ///
  /// In en, this message translates to:
  /// **'Could not load this goal'**
  String get goalFailed;

  /// Goal page
  ///
  /// In en, this message translates to:
  /// **'Your data is safe on this phone.'**
  String get goalFailedHelp;

  /// Goal page: sign of the menu
  ///
  /// In en, this message translates to:
  /// **'More for this goal'**
  String get goalMore;

  /// Goal page: row of the menu
  ///
  /// In en, this message translates to:
  /// **'Archive goal'**
  String get goalArchive;

  /// Line with Undo for 10 seconds
  ///
  /// In en, this message translates to:
  /// **'Goal archived'**
  String get goalArchived;

  /// Line after Undo
  ///
  /// In en, this message translates to:
  /// **'Goal is back'**
  String get goalBack;

  /// Line when Archive goal failed
  ///
  /// In en, this message translates to:
  /// **'Could not archive the goal. Please try again.'**
  String get goalNotArchived;

  /// Line when Undo failed
  ///
  /// In en, this message translates to:
  /// **'Could not bring the goal back. Please try again.'**
  String get goalNotBack;

  /// Goal page: more than six missed months
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 earlier month} other{{count} earlier months}}, then {months}'**
  String goalEarlierMissed(int count, String months);

  /// Goal page: the first month is still to come
  ///
  /// In en, this message translates to:
  /// **'starts in {month}'**
  String goalStartsIn(String month);

  /// Goal page
  ///
  /// In en, this message translates to:
  /// **'{done} of {all} months completed'**
  String goalMonthsDone(int done, int all);

  /// Goal page: title of the table
  ///
  /// In en, this message translates to:
  /// **'Month by month'**
  String get goalTable;

  /// Goal page: the words in the brackets have their colour
  ///
  /// In en, this message translates to:
  /// **'{invested} and {returns} count together. {less}: the month is over and below the target. {toGo}: this month is still open. {done}: the month reached its target.'**
  String goalLegend(
    String invested,
    String returns,
    String less,
    String toGo,
    String done,
  );

  /// Goal page: table
  ///
  /// In en, this message translates to:
  /// **'Invested'**
  String get goalInvested;

  /// Goal page: table
  ///
  /// In en, this message translates to:
  /// **'Returns'**
  String get goalReturns;

  /// Goal page: table, a month that is over
  ///
  /// In en, this message translates to:
  /// **'less'**
  String get goalLess;

  /// Goal page: table, this month
  ///
  /// In en, this message translates to:
  /// **'to go'**
  String get goalToGo;

  /// Goal page: table
  ///
  /// In en, this message translates to:
  /// **'Target'**
  String get goalTargetHead;

  /// Goal page: table
  ///
  /// In en, this message translates to:
  /// **'Running Total'**
  String get goalRunning;

  /// Goal page and form: no amount
  ///
  /// In en, this message translates to:
  /// **'—'**
  String get goalNothing;

  /// Goal page: table, returns of a month
  ///
  /// In en, this message translates to:
  /// **'+ {amount}'**
  String goalPlus(String amount);

  /// Goal page: table, first row
  ///
  /// In en, this message translates to:
  /// **'Before {month}'**
  String goalBefore(String month);

  /// Goal page: table, last row
  ///
  /// In en, this message translates to:
  /// **'After {month}'**
  String goalAfter(String month);

  /// Goal page: table, button
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 more month} other{{count} more months}}'**
  String goalMoreMonths(int count);

  /// Goal page: table, sum
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 month} other{{count} months}} · {done} completed'**
  String goalSum(int count, int done);

  /// Goal page
  ///
  /// In en, this message translates to:
  /// **'Linked Bonds'**
  String get goalBonds;

  /// Goal page: linked bond
  ///
  /// In en, this message translates to:
  /// **'interest received'**
  String get goalInterest;

  /// Goals, read aloud: linked bond
  ///
  /// In en, this message translates to:
  /// **'Open {company}'**
  String goalOpenBond(String company);

  /// Goal page
  ///
  /// In en, this message translates to:
  /// **'No bonds linked to this goal'**
  String get goalNoBonds;

  /// Goal page
  ///
  /// In en, this message translates to:
  /// **'Link bonds from your portfolio so their payouts count toward this goal.'**
  String get goalNoBondsHelp;

  /// Goal page: button, opens the Portfolio
  ///
  /// In en, this message translates to:
  /// **'Link a bond'**
  String get goalLinkBond;

  /// All goal pages: the last Sync failed
  ///
  /// In en, this message translates to:
  /// **'Could not sync'**
  String get goalSyncFailed;

  /// All goal pages: the last Sync failed
  ///
  /// In en, this message translates to:
  /// **'The source did not answer. You see the last known facts from {day}.'**
  String goalSyncFailedHelp(String day);

  /// All goal pages: the first Sync failed
  ///
  /// In en, this message translates to:
  /// **'The source did not answer.'**
  String get goalSyncFailedFirst;

  /// Move to Portfolio. Head card
  ///
  /// In en, this message translates to:
  /// **'{yield}% · Broker: {broker}'**
  String moveYieldAndBroker(String yield, String broker);

  /// Move to Portfolio. Head card, a bond without Expected Yield
  ///
  /// In en, this message translates to:
  /// **'Broker: {broker}'**
  String moveBrokerOnly(String broker);

  /// Move to Portfolio. Purchased Quantity, empty
  ///
  /// In en, this message translates to:
  /// **'e.g. 100'**
  String get moveQuantityHint;

  /// Move to Portfolio. Invested Amount, empty
  ///
  /// In en, this message translates to:
  /// **'e.g. 1,00,000'**
  String get moveAmountHint;

  /// Move to Portfolio. Beside the name Invested Amount
  ///
  /// In en, this message translates to:
  /// **'Maximum {amount}'**
  String moveMaximumBeside(String amount);

  /// Move to Portfolio. Demat / Broker Ref, empty
  ///
  /// In en, this message translates to:
  /// **'e.g. Zerodha-Kite'**
  String get moveBrokerHint;

  /// Move to Portfolio. Button under Demat / Broker Ref
  ///
  /// In en, this message translates to:
  /// **'From your Watchlist: {broker}'**
  String moveBrokerOffer(String broker);

  /// Move to Portfolio. Under Purchase Date
  ///
  /// In en, this message translates to:
  /// **'Purchase Date: enter a day from 1 Jan 1990 on.'**
  String get movePurchaseTooEarly;

  /// Move to Portfolio. Under Purchase Date
  ///
  /// In en, this message translates to:
  /// **'Purchase Date: the bond ended on {day}.'**
  String moveBondEnded(String day);

  /// Move to Portfolio. Title of the second card
  ///
  /// In en, this message translates to:
  /// **'INTEREST CREDIT DAY'**
  String get moveDayBand;

  /// Move to Portfolio. Interest Credit Day, closed
  ///
  /// In en, this message translates to:
  /// **'Day of the month'**
  String get moveDay;

  /// Move to Portfolio. Under the day of the websites
  ///
  /// In en, this message translates to:
  /// **'From the bond websites. Tap the pencil if your broker tells another day.'**
  String get moveDayFromWebsites;

  /// Move to Portfolio. Under an own day of the Watchlist
  ///
  /// In en, this message translates to:
  /// **'Your own day from the Watchlist. Tap the pencil if your broker tells another day.'**
  String get moveDayOwn;

  /// Move to Portfolio. Under an unknown day
  ///
  /// In en, this message translates to:
  /// **'No website tells this day. Tap the pencil to enter it.'**
  String get moveDayUnknown;

  /// Move to Portfolio. Interest Credit Day, open
  ///
  /// In en, this message translates to:
  /// **'Day of the month, 1 to 31'**
  String get moveDayBox;

  /// Move to Portfolio. Interest Credit Day, open and empty
  ///
  /// In en, this message translates to:
  /// **'e.g. 15'**
  String get moveDayHint;

  /// Move to Portfolio. Under the open box of the day
  ///
  /// In en, this message translates to:
  /// **'Website: {day}'**
  String moveDayWebsite(String day);

  /// Move to Portfolio. Under the open box of the day
  ///
  /// In en, this message translates to:
  /// **'Website: not known'**
  String get moveDayNotKnown;

  /// Move to Portfolio. Button under the open box of the day
  ///
  /// In en, this message translates to:
  /// **'Leave it empty'**
  String get moveDayLeaveEmpty;

  /// Move to Portfolio. Title of the third card
  ///
  /// In en, this message translates to:
  /// **'LINK TO GOAL'**
  String get moveGoalBand;

  /// Move to Portfolio. Button beside the goal
  ///
  /// In en, this message translates to:
  /// **'Update goals →'**
  String get moveUpdateGoals;

  /// Move to Portfolio. Under the goal
  ///
  /// In en, this message translates to:
  /// **'{name} is finished or archived. Choose another goal, or leave it empty.'**
  String moveGoalClosed(String name);

  /// Move to Portfolio. End of the third card
  ///
  /// In en, this message translates to:
  /// **'If your goal already exists, pick it here. Need a new or changed goal? Tap Update goals. What you typed here stays, and you come back here.'**
  String get moveGoalHelp;

  /// Move to Portfolio. Question and list of payouts
  ///
  /// In en, this message translates to:
  /// **'It will be linked to your goal {goal}.'**
  String moveGoalLinked(String goal);

  /// Move to Portfolio. Title of the question
  ///
  /// In en, this message translates to:
  /// **'Move {company} to Portfolio?'**
  String moveAsk(String company);

  /// Move to Portfolio. Button of the question and of the list, while it is stored
  ///
  /// In en, this message translates to:
  /// **'Moving…'**
  String get moveBusy;

  /// Move to Portfolio. Short line after the move
  ///
  /// In en, this message translates to:
  /// **'Moved to Portfolio'**
  String get moveDone;

  /// Move to Portfolio. Title of the red strip
  ///
  /// In en, this message translates to:
  /// **'Could not move the bond'**
  String get moveFailed;

  /// Move to Portfolio. Blue bar above the list of old payouts
  ///
  /// In en, this message translates to:
  /// **'Move to Portfolio: {company}'**
  String movePayoutsBar(String company);

  /// Move to Portfolio. List of old payouts, title
  ///
  /// In en, this message translates to:
  /// **'Did you get these payouts?'**
  String get movePayoutsTitle;

  /// Move to Portfolio. List of old payouts, below the name
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{You bought this bond on {day}. Since then it should have paid 1 time. The amounts are expected, after TDS.} other{You bought this bond on {day}. Since then it should have paid {count} times. The amounts are expected, after TDS.}}'**
  String movePayoutsSince(int count, String day);

  /// Move to Portfolio. List of old payouts, second line
  ///
  /// In en, this message translates to:
  /// **'Compare them with your bank statement. Change an amount that is different. Take the tick away if you did not get it.'**
  String get movePayoutsCompare;

  /// Move to Portfolio. Button above the lines
  ///
  /// In en, this message translates to:
  /// **'Take all ticks away'**
  String get moveTicksAway;

  /// Move to Portfolio. Button above the lines, without a tick
  ///
  /// In en, this message translates to:
  /// **'Tick all'**
  String get moveTickAll;

  /// Move to Portfolio. Name of a tick for a screen reader
  ///
  /// In en, this message translates to:
  /// **'Received on {day}'**
  String moveReceivedOn(String day);

  /// Move to Portfolio. Name of an amount for a screen reader
  ///
  /// In en, this message translates to:
  /// **'Amount of {day}'**
  String moveAmountOf(String day);

  /// Move to Portfolio. Under the day of a line
  ///
  /// In en, this message translates to:
  /// **'As expected'**
  String get moveAsExpected;

  /// Move to Portfolio. Under the day of the first payout
  ///
  /// In en, this message translates to:
  /// **'As expected. The first one can be smaller.'**
  String get moveAsExpectedFirst;

  /// Move to Portfolio. Under the day of a line
  ///
  /// In en, this message translates to:
  /// **'{amount} more than expected'**
  String moveMoreExpected(String amount);

  /// Move to Portfolio. Under the day of a line
  ///
  /// In en, this message translates to:
  /// **'{amount} less than expected'**
  String moveLessExpected(String amount);

  /// Move to Portfolio. Under the day of a line without a tick
  ///
  /// In en, this message translates to:
  /// **'Stays Due'**
  String get moveStaysDue;

  /// Move to Portfolio. Under the day of a ticked line without an amount
  ///
  /// In en, this message translates to:
  /// **'Enter the amount, or take the tick away.'**
  String get moveEnterAmount;

  /// Move to Portfolio. Under the day of a line whose amount cannot be
  ///
  /// In en, this message translates to:
  /// **'Check this amount.'**
  String get moveCheckAmount;

  /// Move to Portfolio. Below the lines
  ///
  /// In en, this message translates to:
  /// **'{count} of {all} received'**
  String moveReceivedCount(int count, int all);

  /// Move to Portfolio. Button of the list
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{Move with 1 payout} other{Move with {count} payouts}}'**
  String moveWithPayouts(int count);

  /// Move to Portfolio. Button of the list without a tick
  ///
  /// In en, this message translates to:
  /// **'Move, add payouts later'**
  String get moveWithoutPayouts;

  /// Settings page: title of the card
  ///
  /// In en, this message translates to:
  /// **'Privacy and Display'**
  String get settingsPrivacy;

  /// Settings page: switch of the app lock
  ///
  /// In en, this message translates to:
  /// **'Biometric authentication'**
  String get lockRow;

  /// Settings page: under the switch
  ///
  /// In en, this message translates to:
  /// **'Fingerprint, face or phone PIN.'**
  String get lockRowHelp;

  /// Settings page: the lock is paused
  ///
  /// In en, this message translates to:
  /// **'Paused until {time}'**
  String lockPausedUntil(String time);

  /// Settings page: ends the pause
  ///
  /// In en, this message translates to:
  /// **'Resume now'**
  String get lockResume;

  /// Settings page: the lock is off
  ///
  /// In en, this message translates to:
  /// **'App lock is off. Anyone who holds your unlocked phone can open the app and see your bonds and amounts.'**
  String get lockOffNote;

  /// Settings page: title of two windows
  ///
  /// In en, this message translates to:
  /// **'Turn off the app lock?'**
  String get lockOffQuestion;

  /// Settings page: card, and the button while the time is not valid
  ///
  /// In en, this message translates to:
  /// **'Pause'**
  String get lockPause;

  /// Settings page: card Pause
  ///
  /// In en, this message translates to:
  /// **'For some hours, at most 24. Comes back by itself.'**
  String get lockPauseHelp;

  /// Settings page: card and button
  ///
  /// In en, this message translates to:
  /// **'Turn off'**
  String get lockOff;

  /// Settings page: card Turn off
  ///
  /// In en, this message translates to:
  /// **'Stays off until you turn it on yourself.'**
  String get lockOffHelp;

  /// Settings page: window of the pause
  ///
  /// In en, this message translates to:
  /// **'Pause the app lock'**
  String get lockPauseTitle;

  /// Settings page: window of the pause
  ///
  /// In en, this message translates to:
  /// **'How long? Then it comes back by itself.'**
  String get lockPauseHow;

  /// Settings page: window of the pause
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 hour} other{{count} hours}}'**
  String lockHours(int count);

  /// Settings page: own hours and minutes
  ///
  /// In en, this message translates to:
  /// **'Custom'**
  String get lockCustom;

  /// Read aloud: box for the hours
  ///
  /// In en, this message translates to:
  /// **'Hours'**
  String get lockHoursField;

  /// Read aloud: box for the minutes
  ///
  /// In en, this message translates to:
  /// **'Minutes'**
  String get lockMinutesField;

  /// Settings page: behind the box
  ///
  /// In en, this message translates to:
  /// **'hours'**
  String get lockHoursUnit;

  /// Settings page: behind the box
  ///
  /// In en, this message translates to:
  /// **'min'**
  String get lockMinutesUnit;

  /// Settings page: window of the pause
  ///
  /// In en, this message translates to:
  /// **'At most 24 hours'**
  String get lockLongest;

  /// Settings page: button
  ///
  /// In en, this message translates to:
  /// **'Pause until {time}'**
  String lockPauseUntil(String time);

  /// Settings page: before the lock is turned off
  ///
  /// In en, this message translates to:
  /// **'The app will open without fingerprint or PIN, also after a restart.'**
  String get lockOffFirst;

  /// Settings page: before the lock is turned off
  ///
  /// In en, this message translates to:
  /// **'Anyone who holds your unlocked phone can see your bonds and amounts.'**
  String get lockOffSecond;

  /// Settings page: before the lock is turned off
  ///
  /// In en, this message translates to:
  /// **'It does not come back by itself. You can turn it on here at any time.'**
  String get lockOffThird;

  /// Settings page: button
  ///
  /// In en, this message translates to:
  /// **'Keep the lock'**
  String get lockKeep;

  /// In the window of Android
  ///
  /// In en, this message translates to:
  /// **'Confirm to pause the app lock'**
  String get lockAskPause;

  /// In the window of Android
  ///
  /// In en, this message translates to:
  /// **'Confirm to turn the app lock off'**
  String get lockAskOff;

  /// In the window of Android
  ///
  /// In en, this message translates to:
  /// **'Confirm to turn the app lock on'**
  String get lockAskOn;

  /// Settings page: short line
  ///
  /// In en, this message translates to:
  /// **'App lock is paused'**
  String get lockIsPaused;

  /// Settings page: short line
  ///
  /// In en, this message translates to:
  /// **'App lock is off'**
  String get lockIsOff;

  /// Settings page: short line
  ///
  /// In en, this message translates to:
  /// **'App lock is on'**
  String get lockIsOn;

  /// Settings page: short line
  ///
  /// In en, this message translates to:
  /// **'Set a screen lock on your phone first'**
  String get lockNoScreenLock;

  /// Settings page: line when the change failed
  ///
  /// In en, this message translates to:
  /// **'Could not change the app lock. Please try again.'**
  String get lockNotChanged;

  /// Settings page: the engine gave no answer
  ///
  /// In en, this message translates to:
  /// **'Could not load the setting'**
  String get lockNotRead;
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
