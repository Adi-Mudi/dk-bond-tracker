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
  String get faultMessage => 'The app could not start. Tap Try again.';

  @override
  String get tryAgain => 'Try again';

  @override
  String get faultHelp =>
      'Do not uninstall the app. That deletes your saved data.';

  @override
  String get appNameDanger => 'DK Bond Alert, danger alert';

  @override
  String get appNameSign => 'DK';

  @override
  String get appNameRest => 'Bond Alert';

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
  String get syncNothing => 'Sync, nothing to update yet';

  @override
  String get syncRunning => 'Syncing…';

  @override
  String get timeNow => 'just now';

  @override
  String timeMinutes(int count) {
    return '$count min ago';
  }

  @override
  String timeHours(int count) {
    return '${count}h ago';
  }

  @override
  String timeDays(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count days ago',
      one: '1 day ago',
    );
    return '$_temp0';
  }

  @override
  String shortHours(int count) {
    return '${count}h';
  }

  @override
  String shortDays(int count) {
    return '${count}d';
  }

  @override
  String get syncSoon => 'Sync, coming soon';

  @override
  String syncDone(String time) {
    return 'Sync now, updated $time';
  }

  @override
  String get syncFailed => 'Sync failed, try again';

  @override
  String syncFailedLast(String time) {
    return 'Sync failed, last updated $time';
  }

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
  String get comingSoon => 'COMING SOON';

  @override
  String get ledgerSoon => 'Your watched bonds will appear here.';

  @override
  String get close => 'Close';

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
      'The ISIN is not complete. Enter all 12 characters.';

  @override
  String get isinMistyped =>
      'The last number does not fit. Check the ISIN, or tap Fetch.';

  @override
  String slipCountry(int place, String letter) {
    return 'Indian ISINs start with IN. Change character $place to $letter.';
  }

  @override
  String get slipIssuerType =>
      'Character 3 is wrong. Use E (company) or a number (government).';

  @override
  String get slipCompany => 'After INE comes a number. Change character 4.';

  @override
  String slipSign(int place) {
    return 'Character $place must be a letter or a number.';
  }

  @override
  String get slipLastDigit => 'Character 12 must be a number.';

  @override
  String get slipLength =>
      'Too long. An ISIN has 12 characters. Delete the extra ones.';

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
    return 'Company code $code is not in our list. Check it, or tap Fetch.';
  }

  @override
  String unknownType(String type) {
    return 'Bond type $type is not in our list. Check it, or tap Fetch.';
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
    return 'Swap characters $first and $second';
  }

  @override
  String hintExtra(int place, String typed) {
    return 'Remove character $place: $typed';
  }

  @override
  String hintMissing(int place, String meant) {
    return 'Add $meant as character $place';
  }

  @override
  String get hintInText => 'ISIN found in your text';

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
  String get lookupChecking => 'Checking';

  @override
  String get lookupFound => 'Found';

  @override
  String get lookupNotFound => 'Not Found';

  @override
  String get notFoundMessage =>
      'No bond website knows this ISIN. Check each letter and number.';

  @override
  String get lookupOffline => 'Offline';

  @override
  String get offlineMessage => 'No internet. Turn on Wi-Fi or mobile data.';

  @override
  String get lookupNoAnswer => 'No answer';

  @override
  String get noAnswerMessage => 'Bond websites did not answer. Wait a minute.';

  @override
  String get lookupAppError => 'App error';

  @override
  String get appErrorMessage => 'The app had a problem. Please try again.';

  @override
  String get groupIdentity => 'A. IDENTITY';

  @override
  String get groupIdentityTag => 'Fetched facts';

  @override
  String get groupEconomics => 'B. FINANCIAL ECONOMICS';

  @override
  String get groupTerms => 'C. STRUCTURE & TERMS';

  @override
  String get factMissing => 'not available';

  @override
  String get factCompany => 'Company Name';

  @override
  String get factRating => 'Rating';

  @override
  String get factAgency => 'Rating Agency';

  @override
  String get factCoupon => 'Coupon (%)';

  @override
  String get expectedYield => 'Expected Yield (%)';

  @override
  String get expectedYieldHint => 'e.g. 9.65';

  @override
  String get percentNotNumber =>
      'Use only numbers and a point, for example 9.65.';

  @override
  String get percentOutOfRange => 'Enter a number from 0 to 100.';

  @override
  String get percentTooManyDecimals =>
      'Use at most 2 decimals, for example 9.65.';

  @override
  String get groupTarget => 'D. TARGET PARAMETERS';

  @override
  String get targetInvested => 'Target Invested (₹)';

  @override
  String get targetInvestedHint => 'e.g. 2,00,000';

  @override
  String get plannedQuantity => 'Planned Quantity';

  @override
  String get plannedQuantityHint => 'e.g. 200';

  @override
  String get amountNotNumber =>
      'Amount: use only numbers and a point, for example 2,00,000.';

  @override
  String get amountNotAboveZero => 'Amount: enter more than 0.';

  @override
  String get amountTooManyDecimals =>
      'Amount: use at most 2 decimals, for example 1,500.50.';

  @override
  String get amountTooLarge => 'Amount: too large. Check it.';

  @override
  String get quantityNotWhole =>
      'Quantity: enter a whole number, for example 200.';

  @override
  String get quantityOutOfRange => 'Quantity: enter 1 to 1,00,00,000 units.';

  @override
  String get valuePerUnit => 'Value per unit';

  @override
  String get valuePerUnitHow => '= Target Invested ÷ Planned Quantity';

  @override
  String valueBelow(String value) {
    return 'Below $value';
  }

  @override
  String get amountDots => '₹ ••••';

  @override
  String get amountHidden => 'hidden';

  @override
  String get broker => 'Broker Platform';

  @override
  String get brokerHint => 'Type or select a broker';

  @override
  String get brokerOther => 'Or type any other name.';

  @override
  String get brokerTooLong => 'Broker: use at most 60 characters.';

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
  String get factSecured => 'Secured bond';

  @override
  String get creditDayHelp =>
      'Day of the month when the interest is paid to your bank account.';

  @override
  String get defaultHistory => 'Default History';

  @override
  String get defaultHistoryOff => 'Not checked yet';

  @override
  String get defaultHistoryHelp =>
      'Later, the app will check if this company ever missed a payment on any of its bonds.';

  @override
  String get securedHelp =>
      'Backed by assets of the issuer, which are used first to repay these bondholders.';

  @override
  String get unrated => 'Unrated';

  @override
  String get unratedNote =>
      'No agency has rated this bond. Treat it as high risk.';

  @override
  String agenciesDiffer(String ratings) {
    return 'Agencies differ: $ratings';
  }

  @override
  String get noAgency => 'None';

  @override
  String get ratingUnknown => 'Not known';

  @override
  String get ratingUnknownNote => 'Rating not known. Tap Fetch again.';

  @override
  String get lowRatingNote => 'High risk: you may not get your money back.';

  @override
  String get unsecured => 'Unsecured';

  @override
  String get unsecuredNote => 'No assets protect your money.';

  @override
  String atMaturityNote(String date) {
    return 'All interest comes on $date. No early warning.';
  }

  @override
  String get atMaturityNoteNoDate =>
      'All interest comes when the bond ends. No early warning.';

  @override
  String nextInterest(String date) {
    return 'Next interest: $date';
  }

  @override
  String nextInterestEstimated(String date) {
    return 'Next interest: $date (estimated)';
  }

  @override
  String riskRating(String rating) {
    return 'Rating $rating';
  }

  @override
  String riskSummary(int count, String signs) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count risk signs: $signs',
      one: '1 risk sign: $signs',
    );
    return '$_temp0';
  }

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
      other: 'A bond website asked us to wait. Try again in $seconds seconds.',
      one: 'A bond website asked us to wait. Try again in 1 second.',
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
