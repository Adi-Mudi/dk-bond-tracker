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

  @override
  String get tabAddForm => 'ADD FORM';

  @override
  String get tabLedger => 'LEDGER';

  @override
  String get addFormTitle => 'Add Bond to Watchlist';

  @override
  String get addFormStep => 'STEP 01';

  @override
  String get isinLookupLabel => 'Quick ISIN Lookup';

  @override
  String get isin => 'ISIN';

  @override
  String get clearIsin => 'Clear ISIN';

  @override
  String get isinInvalid =>
      'Enter the 12-character ISIN, for example INE601U07236.';

  @override
  String get isinMistyped =>
      'This ISIN has a typing mistake. Check each letter and number.';

  @override
  String slipCountry(int place, String letter) {
    return 'Character $place must be $letter. Indian ISINs start with IN.';
  }

  @override
  String get slipIssuerType =>
      'Character 3 is wrong. Companies have E, government bonds a number.';

  @override
  String get slipCompany =>
      'Character 4 must be a number when character 3 is E.';

  @override
  String slipSign(int place) {
    return 'Character $place must be a letter or a number.';
  }

  @override
  String get slipLastDigit => 'Character 12 must be a number.';

  @override
  String get slipLength =>
      'Too long. An ISIN has 12 characters. The extra one can be anywhere.';

  @override
  String isinCount(int count, int total) {
    return '$count of $total';
  }

  @override
  String isinCountWrong(int count, int total) {
    return '$count of $total · check';
  }

  @override
  String unknownCompany(String code) {
    return 'Please check characters 4 to 7: $code is no known bond company. If it is right, Fetch still works.';
  }

  @override
  String unknownType(String type) {
    return 'Please check characters 8 and 9: $type is no known security type. If it is right, Fetch still works.';
  }

  @override
  String companyBonds(String company, int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$company · $count bonds',
      one: '$company · 1 bond',
    );
    return '$_temp0';
  }

  @override
  String showAllBonds(int count) {
    return 'Show all $count';
  }

  @override
  String get bondNotInList => 'Not in the list? Type the full ISIN.';

  @override
  String get isinFits => 'ISIN complete';

  @override
  String get didYouMean => 'Did you mean? Tap the right one.';

  @override
  String hintPlace(int place, String meant, String typed) {
    return 'Character $place: $meant, not $typed';
  }

  @override
  String hintSwapped(int first, int second) {
    return 'Characters $first and $second change places';
  }

  @override
  String hintExtra(int place, String typed) {
    return 'Without character $place: $typed';
  }

  @override
  String hintMissing(int place, String meant) {
    return 'Character $place was missing: $meant';
  }

  @override
  String get hintInText => 'The ISIN in your text';

  @override
  String signLetter(String sign) {
    return 'letter $sign';
  }

  @override
  String signNumber(String sign) {
    return 'number $sign';
  }

  @override
  String get fetch => 'Fetch';

  @override
  String get retry => 'Retry';

  @override
  String get lookupChecking => 'Checking';

  @override
  String get lookupFound => 'Found (NSDL/BSE)';

  @override
  String get lookupNotFound => 'Not Found';

  @override
  String get lookupOffline => 'Offline';

  @override
  String get lookupBanner =>
      'Could not reach the depository. What you typed is kept.';

  @override
  String get groupIdentity => 'A. IDENTITY';

  @override
  String get groupIdentityTag => 'NSDL Fetch';

  @override
  String get groupEconomics => 'B. FINANCIAL ECONOMICS';

  @override
  String get groupTerms => 'C. STRUCTURE & TERMS';

  @override
  String get autoChip => 'auto';

  @override
  String get factMissing => 'not available';

  @override
  String get isinLocked => 'ISIN (Locked):';

  @override
  String get isinImmutable => 'IMMUTABLE';

  @override
  String get factCompany => 'Company Name';

  @override
  String get factRating => 'Rating';

  @override
  String get factAgency => 'Rating Agency';

  @override
  String get factCoupon => 'Coupon (%)';

  @override
  String get factFaceValue => 'Face Value (₹)';

  @override
  String get factPayoutCycle => 'Payout Cycle';

  @override
  String get factIssuerType => 'Issuer Type';

  @override
  String get factListingStatus => 'Listing Status';

  @override
  String get factMaturityDate => 'Maturity Date';

  @override
  String get factCreditDay => 'Interest Credit Day';

  @override
  String get factSecured => 'Secured NCD Instrument';

  @override
  String get creditDayHelp =>
      'Day of month the interest amount is credited to registered account.';

  @override
  String get securedHelp =>
      'Asset-backed issue with senior claim on the issuer.';

  @override
  String get yes => 'Yes';

  @override
  String get no => 'No';

  @override
  String get issuerCorporateBond => 'Corporate bond';

  @override
  String get issuerNcd => 'NCD';

  @override
  String get issuerSdi => 'SDI';

  @override
  String get issuerGovernment => 'Government';

  @override
  String get issuerFd => 'FD';

  @override
  String get issuerNbfc => 'NBFC';

  @override
  String get cycleMonthly => 'Monthly';

  @override
  String get cycleQuarterly => 'Quarterly';

  @override
  String get cycleHalfYearly => 'Half-yearly';

  @override
  String get cycleAnnual => 'Annual';

  @override
  String get cycleAtMaturity => 'At maturity';

  @override
  String get listingListed => 'Listed';

  @override
  String get listingUnlisted => 'Unlisted';

  @override
  String lookupWait(int seconds) {
    String _temp0 = intl.Intl.pluralLogic(
      seconds,
      locale: localeName,
      other: 'The depository asked us to wait. Try again in $seconds seconds.',
      one: 'The depository asked us to wait. Try again in 1 second.',
    );
    return '$_temp0';
  }

  @override
  String get agencyCrisil => 'CRISIL';

  @override
  String get agencyIcra => 'ICRA';

  @override
  String get agencyCare => 'CARE';

  @override
  String get agencyAcuite => 'Acuite';

  @override
  String get agencyIndiaRatings => 'India Ratings';

  @override
  String get agencyOther => 'Other';
}
