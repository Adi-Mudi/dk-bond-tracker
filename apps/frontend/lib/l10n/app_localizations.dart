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

  /// Read aloud: the grey sync button before the first sync
  ///
  /// In en, this message translates to:
  /// **'Sync, nothing to update yet'**
  String get syncNothing;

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

  /// Ledger page until the list is built
  ///
  /// In en, this message translates to:
  /// **'Your watched bonds will appear here.'**
  String get ledgerSoon;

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

  /// Red strip: no bond website answered
  ///
  /// In en, this message translates to:
  /// **'Bond websites did not answer. Wait a minute.'**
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

  /// Add form: tag of group A
  ///
  /// In en, this message translates to:
  /// **'Fetched facts'**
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
  /// **'₹ ••••'**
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

  /// Under the suggested broker names
  ///
  /// In en, this message translates to:
  /// **'Or type any other name.'**
  String get brokerOther;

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
  /// **'Secured bond'**
  String get factSecured;

  /// Under Interest Credit Day
  ///
  /// In en, this message translates to:
  /// **'Day of the month when the interest is paid to your bank account.'**
  String get creditDayHelp;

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

  /// Under Secured bond
  ///
  /// In en, this message translates to:
  /// **'Backed by assets of the issuer, which are used first to repay these bondholders.'**
  String get securedHelp;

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

  /// Under Rating, when agencies give one bond different ratings
  ///
  /// In en, this message translates to:
  /// **'Agencies differ: {ratings}'**
  String agenciesDiffer(String ratings);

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

  /// In place of Secured bond, when the bond is not secured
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
