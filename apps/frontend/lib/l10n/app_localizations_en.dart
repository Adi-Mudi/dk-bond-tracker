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
  String get faultStorage =>
      'Phone storage is full — free some space and try again.';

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
  String get syncFirst => 'Sync now, not updated yet';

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
  String olderFacts(String names) {
    return 'Bond website down. This is old data: $names.';
  }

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
  String noAnswerWait(int seconds) {
    String _temp0 = intl.Intl.pluralLogic(
      seconds,
      locale: localeName,
      other: 'Bond websites down. Tap Fetch again in $seconds seconds.',
      one: 'Bond websites down. Tap Fetch again in 1 second.',
    );
    return '$_temp0';
  }

  @override
  String get noAnswerMessage => 'Bond websites down. Tap Fetch again.';

  @override
  String get lookupAppError => 'App error';

  @override
  String get appErrorMessage => 'The app had a problem. Please try again.';

  @override
  String get groupIdentity => 'A. IDENTITY';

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
  String get amountDots => '••••';

  @override
  String get amountHidden => 'hidden';

  @override
  String get broker => 'Broker Platform';

  @override
  String get brokerHint => 'Type or select a broker';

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
  String get factSecured => 'Security';

  @override
  String get defaultHistory => 'Default History';

  @override
  String get defaultHistoryOff => 'Not checked yet';

  @override
  String get defaultHistoryHelp =>
      'Later, the app will check if this company ever missed a payment on any of its bonds.';

  @override
  String get unrated => 'Unrated';

  @override
  String get unratedNote =>
      'No agency has rated this bond. Treat it as high risk.';

  @override
  String ratingDanger(String what) {
    return 'Danger: $what';
  }

  @override
  String agencyLowered(String agency) {
    return '$agency lowered it';
  }

  @override
  String agencyLoweredTo(String agency, String rating) {
    return '$agency lowered it to $rating';
  }

  @override
  String agencyBelowFirst(String agency) {
    return '$agency below first rating';
  }

  @override
  String agencyBelowKnown(String agency) {
    return '$agency below first known rating';
  }

  @override
  String agencyRaised(String agency) {
    return '$agency raised it';
  }

  @override
  String agencyRaisedTo(String agency, String rating) {
    return '$agency raised it to $rating';
  }

  @override
  String agenciesLowered(int count) {
    return '$count agencies lowered it';
  }

  @override
  String agenciesBelowFirst(int count) {
    return '$count agencies below first rating';
  }

  @override
  String agenciesRaised(int count) {
    return '$count agencies raised it';
  }

  @override
  String ratingStep(String from, String to) {
    return '$from to $to';
  }

  @override
  String ratingStepTo(String rating) {
    return 'lowered to $rating';
  }

  @override
  String ratingStepUp(String rating) {
    return 'raised to $rating';
  }

  @override
  String ratingIn(String what, String month) {
    return '$what in $month';
  }

  @override
  String ratingNoDate(String what) {
    return '$what, date not known';
  }

  @override
  String changeIn(String month) {
    return 'In $month';
  }

  @override
  String belowRating(String rating, String month) {
    return 'below $rating of $month';
  }

  @override
  String belowRatingNoDate(String rating) {
    return 'below $rating, date not known';
  }

  @override
  String ofAgency(String agency, String what) {
    return '$agency: $what';
  }

  @override
  String firstRatingWas(String what) {
    return 'First rating: $what';
  }

  @override
  String firstKnownWas(String what) {
    return 'First known: $what';
  }

  @override
  String agencyWatches(String agency) {
    return '$agency watches this rating, it may be lowered';
  }

  @override
  String get agenciesDiffer => 'Agencies differ';

  @override
  String get allRatings => 'All ratings';

  @override
  String moreAgencies(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'and $count more agencies',
      one: 'and 1 more agency',
    );
    return '$_temp0';
  }

  @override
  String get dateNotKnown => 'Date not known';

  @override
  String get extraSupport => 'Extra support (CE)';

  @override
  String get extraSupportNote =>
      'A guarantee or similar support makes this rating higher.';

  @override
  String get ratingHistory => 'Rating history';

  @override
  String get more => 'More';

  @override
  String get moreRatingHistory => 'More about the rating history';

  @override
  String get moreSecurity => 'More. How is it secured?';

  @override
  String get changeLowered => 'Lowered';

  @override
  String get changeRaised => 'Raised';

  @override
  String get changeFirstRating => 'First rating';

  @override
  String get changeFirstKnown => 'First known';

  @override
  String get changeWithdrawn => 'Withdrawn';

  @override
  String get ratingLatest => 'Latest';

  @override
  String get changeRatedAgain => 'Rated again';

  @override
  String get noRating => 'no rating';

  @override
  String get secured => 'Secured';

  @override
  String covered(String percent) {
    return '$percent% covered';
  }

  @override
  String get coverNotKnown => 'Cover not known';

  @override
  String coverPrincipal(String percent) {
    return 'Assets cover $percent% of principal.';
  }

  @override
  String coverPrincipalAndInterest(String percent) {
    return 'Assets cover $percent% of principal and interest.';
  }

  @override
  String get coverNoPercent => 'Asset cover not known.';

  @override
  String get coverNothing => 'Asset details not known.';

  @override
  String get howSecured => 'How is it secured?';

  @override
  String get howSecuredText =>
      'The company pledged assets for this bond. If it cannot pay, these assets can be sold to pay you back.';

  @override
  String get websiteText => 'Text of the website:';

  @override
  String get noEndDate => 'No end date';

  @override
  String get noEndDateNote =>
      'This bond never ends. You get your money back only if the company pays it back early, or if you sell it.';

  @override
  String endedNote(String date) {
    return 'This bond already ended on $date. You cannot buy it any more.';
  }

  @override
  String get riskEnded => 'Already ended';

  @override
  String get riskLowered => 'Rating lowered';

  @override
  String get riskLowCover => 'Low asset cover';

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
  String get noCoupon => 'No coupon';

  @override
  String zeroCouponNote(String date) {
    return 'Zero coupon bond: no interest on the way. All your money comes on $date.';
  }

  @override
  String get zeroCouponNoteNoDate =>
      'Zero coupon bond: no interest on the way. All your money comes when the bond ends.';

  @override
  String get deepDiscountNote =>
      'Deep discount bond: it pays little interest and is sold far below its face value.';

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
  String get agencyOther => 'Another agency';

  @override
  String editFact(String name) {
    return 'Edit $name';
  }

  @override
  String get yourValue => 'your value';

  @override
  String youChanged(String value) {
    return 'You changed this. Website: $value';
  }

  @override
  String typedWebsite(String value) {
    return 'You typed this. Website: $value';
  }

  @override
  String beforeNow(String before, String now) {
    return '$before → $now';
  }

  @override
  String coverBefore(String percent) {
    return 'Cover $percent%';
  }

  @override
  String newDetails(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count bonds have new details',
      one: '1 bond has new details',
    );
    return '$_temp0';
  }

  @override
  String get newTag => 'New';

  @override
  String youChangedCount(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'You changed $count details',
      one: 'You changed 1 detail',
    );
    return '$_temp0';
  }

  @override
  String changedOne(String name) {
    return '$name does not match the website. Check it, or save as it is.';
  }

  @override
  String changedMany(String names, String last) {
    return '$names and $last do not match the website. Check them, or save as they are.';
  }

  @override
  String get fromWebsite => 'from the website';

  @override
  String get websiteNothing => 'Website: nothing found';

  @override
  String get useIt => 'Use it';

  @override
  String useWebsite(String name) {
    return 'Use the website\'s value for $name';
  }

  @override
  String betterRating(String own, String website) {
    return 'Your rating $own is better than the website: $website';
  }

  @override
  String betterRatingHelp(String website) {
    return 'To keep you safe, the app uses $website for its warnings.';
  }

  @override
  String get noWebsiteRating => 'No website confirms this rating.';

  @override
  String get atMaturityClosed =>
      'This bond pays at maturity. Change the Payout Cycle first.';

  @override
  String get companyTooLong => 'Use at most 120 characters.';

  @override
  String get couponWrong => 'Enter a number from 0 to 100, for example 8.34.';

  @override
  String get faceValueWrong => 'Enter an amount from ₹0.01 to ₹1,00,00,00,000.';

  @override
  String get creditDayWrong => 'Enter a day from 1 to 31.';

  @override
  String get sourceNote => 'Source Note';

  @override
  String get sourceNoteHint => 'Where you found this bond';

  @override
  String get sourceNoteTooLong => 'Source Note: use at most 200 characters.';

  @override
  String get saveToWatchlist => 'Save to Watchlist';

  @override
  String get saveChanges => 'Save changes';

  @override
  String get alreadyBought => 'I already bought this bond';

  @override
  String get cancel => 'Cancel';

  @override
  String get fetchFirst => 'Enter an ISIN and tap Fetch first.';

  @override
  String refusedSame(String isin, String broker) {
    return '$isin already in watchlist (Broker: $broker)';
  }

  @override
  String get refusedSameHelp =>
      'Choose another broker, or change the saved bond.';

  @override
  String get refusedCompany => 'You already watch another bond of this company';

  @override
  String refusedCompanyHelp(String bond) {
    return '$bond. Remove it first, or add a bond of another company.';
  }

  @override
  String get changedMeanwhile => 'This bond was changed or removed meanwhile';

  @override
  String get changedMeanwhileHelp => 'Tap Cancel and open it again.';

  @override
  String get saveFailed => 'Could not save the bond';

  @override
  String get saveFailedHelp => 'Your typed values are still here.';

  @override
  String get dismiss => 'Dismiss';

  @override
  String get saved => 'Saved to Watchlist';

  @override
  String riskierBond(String rating) {
    return 'Riskier bond: $rating';
  }

  @override
  String highRiskBond(String rating) {
    return 'High risk bond: $rating';
  }

  @override
  String get highRiskUnknown => 'High risk bond: rating not known';

  @override
  String ratingBy(String rating, String agency) {
    return 'Rating $rating · $agency';
  }

  @override
  String get noAgencyRated => 'No agency has rated this bond';

  @override
  String get ratingNotKnown => 'Rating not known';

  @override
  String riskierWhy(String rating) {
    return '$rating is riskier than A. In bad times the company may have trouble paying you.';
  }

  @override
  String get treatAsHigh => 'Treat it as high risk.';

  @override
  String get noWebsiteTold =>
      'No website told the rating. Treat it as high risk.';

  @override
  String saveAnywayIn(int seconds) {
    String _temp0 = intl.Intl.pluralLogic(
      seconds,
      locale: localeName,
      other: 'Save anyway in $seconds seconds',
      one: 'Save anyway in 1 second',
    );
    return '$_temp0';
  }

  @override
  String saveIn(int seconds) {
    String _temp0 = intl.Intl.pluralLogic(
      seconds,
      locale: localeName,
      other: 'Save to Watchlist in $seconds seconds',
      one: 'Save to Watchlist in 1 second',
    );
    return '$_temp0';
  }

  @override
  String get understand => 'I understand, save anyway';

  @override
  String get goBack => 'Go back';

  @override
  String get statWatching => 'WATCHING';

  @override
  String get statAlerts => 'ALERTS';

  @override
  String bondsWatched(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'bonds',
      one: 'bond',
      zero: 'nothing yet',
    );
    return '$_temp0';
  }

  @override
  String ratingsLowered(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'ratings lowered',
      one: 'rating lowered',
      zero: 'all clear',
    );
    return '$_temp0';
  }

  @override
  String get critical => 'Critical';

  @override
  String get seeDetails => 'See details';

  @override
  String get tierDanger => 'Danger';

  @override
  String get tierMaturing => 'Maturing';

  @override
  String get tierWatching => 'Watching';

  @override
  String get tierMatured => 'Ended';

  @override
  String get groupAll => 'All';

  @override
  String groupSpoken(String name, int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count bonds',
      one: '1 bond',
    );
    return '$name, $_temp0';
  }

  @override
  String get sortedBy => 'Sorted by';

  @override
  String get sortMonths => 'Months left';

  @override
  String get sortMonthsHelp => 'Fewest first, then higher yield';

  @override
  String get sortYieldHelp => 'Highest first, then fewer months';

  @override
  String get sortCompany => 'Company name';

  @override
  String get sortCompanyHelp => 'A to Z';

  @override
  String brokers(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count brokers',
      one: '1 broker',
    );
    return '$_temp0';
  }

  @override
  String endsIn(int days) {
    String _temp0 = intl.Intl.pluralLogic(
      days,
      locale: localeName,
      other: 'Ends in $days days',
      one: 'Ends in 1 day',
      zero: 'Ends today',
    );
    return '$_temp0';
  }

  @override
  String get noBroker => 'No broker';

  @override
  String detailsOf(String isin, String broker) {
    return 'Details of $isin, $broker';
  }

  @override
  String get moveToPortfolio => 'Move to Portfolio';

  @override
  String get browseNsdl => 'Browse NSDL Depository List';

  @override
  String get emptyTitle => 'No bonds in your watchlist yet';

  @override
  String get emptyText => 'Tap + and enter an ISIN to add your first bond.';

  @override
  String get addFirstBond => '+ Add first bond';

  @override
  String get loading => 'Loading your bonds';

  @override
  String get loadFailed => 'Could not load your watchlist';

  @override
  String get loadFailedHelp => 'Your bonds are safe on this phone.';

  @override
  String get bondFailed => 'Could not load this bond';

  @override
  String get loadMore => 'Load More';

  @override
  String get top => 'TOP';

  @override
  String get backToTop => 'Back to the top';

  @override
  String tabLedgerCount(int count) {
    return 'LEDGER $count';
  }

  @override
  String syncWait(int seconds) {
    String _temp0 = intl.Intl.pluralLogic(
      seconds,
      locale: localeName,
      other: 'Synced just now. Tap Sync again in $seconds seconds.',
      one: 'Synced just now. Tap Sync again in 1 second.',
    );
    return '$_temp0';
  }

  @override
  String get syncProblem => 'Could not sync your watchlist';

  @override
  String get syncOffline =>
      'No internet. You see the bonds saved on this phone.';

  @override
  String get syncNoAnswer =>
      'Bond websites down. You see the bonds saved on this phone.';

  @override
  String nseSilent(String day) {
    return 'NSE did not answer. Liquidity is from $day. Tap Sync again later.';
  }

  @override
  String get nseSilentNoData => 'NSE did not answer. Tap Sync again later.';

  @override
  String get report => 'Report';

  @override
  String isinCopied(String isin) {
    return 'ISIN copied: $isin';
  }

  @override
  String copyIsin(String isin) {
    return 'Copy ISIN $isin';
  }

  @override
  String get companyMissing => 'Company name missing';

  @override
  String get alertDismissed => 'Alert dismissed';

  @override
  String get undo => 'Undo';

  @override
  String tryAgainIn(int seconds) {
    String _temp0 = intl.Intl.pluralLogic(
      seconds,
      locale: localeName,
      other: 'Try again in $seconds seconds',
      one: 'Try again in 1 second',
    );
    return '$_temp0';
  }

  @override
  String get removePasted => 'A pasted ISIN is not accepted.';

  @override
  String get allNeeded => 'All needed';

  @override
  String get optional => 'Optional';

  @override
  String get needed => 'Needed';

  @override
  String detailsNeeded(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count details still needed',
      one: '1 detail still needed',
    );
    return '$_temp0';
  }

  @override
  String get detailsNeededHelp =>
      'Fill them in from the page of your broker, or tap Fetch again later.';

  @override
  String detailsMissing(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count details missing',
      one: '1 detail missing',
    );
    return '$_temp0';
  }

  @override
  String get fillIn => 'Fill in';

  @override
  String fillInOf(String isin, String broker) {
    return 'Fill in the details of $isin, $broker';
  }

  @override
  String get companyHint => 'Type the company name';

  @override
  String get choose => 'Choose';

  @override
  String get couponHint => 'e.g. 9.50';

  @override
  String get faceValueHint => 'e.g. 1,000';

  @override
  String get creditDayHint => 'e.g. 31';

  @override
  String monthsLeft(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count months left',
      one: '1 month left',
    );
    return '$_temp0';
  }

  @override
  String daysLeft(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count days left',
      one: '1 day left',
      zero: 'Ends today',
    );
    return '$_temp0';
  }

  @override
  String paymentsLeft(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count interest payments left',
      one: '1 interest payment left',
    );
    return '$_temp0';
  }

  @override
  String get noInterestUntilMaturity => 'No interest until maturity';

  @override
  String paidOnce(String date) {
    return 'Paid once: $date';
  }

  @override
  String endedPayout(String date) {
    return 'Ended on $date. No interest is left.';
  }

  @override
  String get noInterest => 'This bond pays no interest.';

  @override
  String get payoutLater =>
      'Months left and next interest show here, when Payout Cycle and Maturity Date are filled in.';

  @override
  String get interestMonthly => 'Interest every month';

  @override
  String get interestQuarterly => 'Interest every 3 months';

  @override
  String get interestHalfYearly => 'Interest every 6 months';

  @override
  String get interestAnnual => 'Interest every year';

  @override
  String get earlyEnd => 'Can end early';

  @override
  String earlyEndFrom(String date) {
    return 'The company may pay back from $date. Then your interest stops.';
  }

  @override
  String get earlyEndNote =>
      'The company may pay back before the end. Then your interest stops.';

  @override
  String get paidLast => 'Paid last';

  @override
  String get paidLastTitle => 'Paid last if the company fails';

  @override
  String get subordinatedNote =>
      'This bond is subordinated: other lenders get their money first.';

  @override
  String get perpetualNote =>
      'This bond is perpetual: other lenders get their money first.';

  @override
  String get liquidity => 'Liquidity';

  @override
  String get gradeLiquid => 'Liquid';

  @override
  String get gradeActive => 'Active';

  @override
  String get gradeThin => 'Thin';

  @override
  String get gradeNoTrades => 'No trades';

  @override
  String daysOf(int traded, int all) {
    return '$traded of $all days';
  }

  @override
  String get notChecked => 'Not checked yet';

  @override
  String get checkBySync => 'Tap Fetch or Sync to check it.';

  @override
  String readingNse(int known, int all) {
    return 'Reading NSE: $known of $all days';
  }

  @override
  String get readingSave => 'You can save the bond now. This box fills itself.';

  @override
  String get readingSaved => 'This box fills itself.';

  @override
  String get goOnReading => 'Tap Fetch or Sync to go on.';

  @override
  String daysRead(int known, int all) {
    return '$known of $all days read';
  }

  @override
  String lastTrade(String date, String meaning) {
    return 'Last trade: $date. $meaning';
  }

  @override
  String get meansLiquid => 'Easy to sell early.';

  @override
  String get meansActive => 'You can usually sell it early.';

  @override
  String get meansThin => 'Hard to sell early.';

  @override
  String get noTradesNote =>
      'No trade on NSE. You may have to keep it until the end.';

  @override
  String get volumeIn => 'Volume in 30 days:';

  @override
  String volumeText(String bonds, String value, String trades) {
    return '$bonds · $value · $trades';
  }

  @override
  String bondsCount(int count, String shown) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$shown bonds',
      one: '1 bond',
    );
    return '$_temp0';
  }

  @override
  String tradesCount(int count, String shown) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$shown trades',
      one: '1 trade',
    );
    return '$_temp0';
  }

  @override
  String get liquidityTitle => 'Liquidity: can you sell it early?';

  @override
  String get moreLiquidity => 'More about liquidity';

  @override
  String daysOfLast(int traded, int all) {
    return '$traded of the last $all trading days';
  }

  @override
  String get lastTradeRow => 'Last trade';

  @override
  String get lastPrice => 'Last price';

  @override
  String get bondsTraded => 'Bonds traded';

  @override
  String get tradedValue => 'Value';

  @override
  String get numberOfTrades => 'Number of trades';

  @override
  String get onTradedDay => 'On a day with trades';

  @override
  String aboutBonds(String bonds) {
    return 'about $bonds';
  }

  @override
  String get noneInTime => 'None in this time';

  @override
  String get planSmallTitle => 'Small quantity for this bond';

  @override
  String planSmall(String plan, int days, int all, String average) {
    return 'You plan to buy $plan. This bond was traded on $days of the last $all days. Average: $average a day.';
  }

  @override
  String get planLargeTitle => 'Large quantity for this bond';

  @override
  String planLarge(String plan, int days, int all, String average) {
    return 'You plan to buy $plan. This bond was traded on $days of the last $all days. Average: only $average a day. Selling early can take many days.';
  }

  @override
  String get latestDays => 'Latest days with trades';

  @override
  String get dayColumn => 'Day';

  @override
  String get bondsColumn => 'Bonds';

  @override
  String get priceColumn => 'Price';

  @override
  String get whatItMeans => 'What it means';

  @override
  String get meaningLiquid =>
      'Many people buy and sell this bond. You can usually sell it early. The price can be lower than what you paid.';

  @override
  String get meaningActive =>
      'Some people buy and sell this bond. You can usually sell it early, but it can take some days. The price can be lower than what you paid.';

  @override
  String get meaningThin =>
      'Few people buy this bond. Selling early can take long, or the price can be much lower.';

  @override
  String meaningNone(String date) {
    return 'Nobody traded this bond on NSE in this time. You may have to keep it until $date. Ask your broker if they buy it back.';
  }

  @override
  String get meaningNoneNoDate =>
      'Nobody traded this bond on NSE in this time. You may have to keep it. Ask your broker if they buy it back.';

  @override
  String fromNse(String date) {
    return 'From NSE, $date. Trades on BSE are not counted.';
  }

  @override
  String get sourcesTitle => 'Where the facts come from';

  @override
  String get moreSources => 'More about where the facts come from';

  @override
  String sourcesLine(int count, String date) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count websites',
      one: '1 website',
    );
    return '$_temp0 · last fetched $date';
  }

  @override
  String lastFetched(String date) {
    return 'Last fetched: $date';
  }

  @override
  String ratingOf(String agency) {
    return 'Rating · $agency';
  }

  @override
  String get youTyped => 'You typed this';

  @override
  String siteTells(String website, String value) {
    return '$website: $value';
  }

  @override
  String olderFrom(String date) {
    return 'older, from $date';
  }

  @override
  String get comingSoonTitle => 'Coming soon';

  @override
  String get soonInterest => 'Interest you will get';

  @override
  String get soonInterestHelp => 'Before and after TDS, each payout and year';

  @override
  String get soonBrokers => 'Compare brokers';

  @override
  String get soonBrokersHelp => 'Best yield for this ISIN';

  @override
  String get soonCoupon => 'Coupon can change';

  @override
  String get soonCouponHelp => 'When the interest rate may go up or down';

  @override
  String get soonReport => 'Report a Fetch problem';

  @override
  String get soonReportHelp =>
      'Tell the developer when Fetch fails three times';

  @override
  String shareOf(String isin) {
    return 'Share the bond $isin';
  }

  @override
  String get shareTitle => 'Share this bond';

  @override
  String get shareHelp =>
      'This is what the other person gets. Your amounts and your note are never in it.';

  @override
  String get shareNow => 'Share picture and text';

  @override
  String get shareFailed => 'Sharing did not work. Try again.';

  @override
  String get typedBySender => 'typed by the sender';

  @override
  String get brokerColumn => 'Broker';

  @override
  String get availableAt => 'Available at:';

  @override
  String brokerYield(String broker, String yield) {
    return '$broker: expected yield $yield';
  }

  @override
  String get factsCanChange =>
      'Facts can change. Check them before you buy. This is not investment advice.';

  @override
  String factsOf(String date) {
    return 'Facts of $date. They can change. Check them before you buy. This is not investment advice.';
  }

  @override
  String getTheApp(String address) {
    return 'Get the app: $address';
  }

  @override
  String appLink(String address) {
    return 'DK Bond Alert app: $address';
  }

  @override
  String isinLine(String isin) {
    return 'ISIN: $isin';
  }

  @override
  String get back => 'Back';

  @override
  String get bondMenu => 'More actions';

  @override
  String get yourPlan => 'Your plan';

  @override
  String get coupon => 'Coupon';

  @override
  String get faceValue => 'Face Value';

  @override
  String get expectedYieldRow => 'Expected Yield';

  @override
  String percentValue(String value) {
    return '$value%';
  }

  @override
  String get viewHistory => 'View history';

  @override
  String get editTarget => 'Edit target';

  @override
  String get removeBond => 'Remove from Watchlist';

  @override
  String get removeTitle => 'Remove from Watchlist?';

  @override
  String get removeType => 'Type the ISIN to confirm';

  @override
  String removeCount(int count) {
    return '$count of 12';
  }

  @override
  String get removeWrong => 'This is not the ISIN of this bond.';

  @override
  String get removeNote =>
      'This entry and its history are deleted. This cannot be undone. Bonds in your Portfolio are never deleted here.';

  @override
  String get remove => 'Remove';

  @override
  String get removeHold => 'Hold 2 seconds to remove';

  @override
  String get removeFailed => 'Could not remove the bond. Please try again.';

  @override
  String get refusedBought =>
      'You already own a bond of this company. Your core rule: one company, one bond.';

  @override
  String get refusedLocked =>
      'This bond is in your Portfolio. Its values can no longer be changed.';

  @override
  String get goalTabList => 'GOALS';

  @override
  String goalTabListCount(int count) {
    return 'GOALS ($count)';
  }

  @override
  String get goalTabForm => 'FORM';

  @override
  String goalTabFormCount(int count) {
    return 'FORM ($count)';
  }

  @override
  String get goalBehind => 'Behind';

  @override
  String get goalDueSoon => 'Due Soon';

  @override
  String get goalOnTrack => 'On Track';

  @override
  String get goalCompleted => 'Completed';

  @override
  String get goalArchivedState => 'Archived';

  @override
  String goalMonths(String from, String to) {
    return '$from to $to';
  }

  @override
  String goalMonthsLeft(String months, String left) {
    return '$months · $left';
  }

  @override
  String get goalSaved => 'SAVED SO FAR';

  @override
  String goalMissedCount(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count months missed',
      one: '1 month missed',
    );
    return '$_temp0';
  }

  @override
  String goalMet(int done, int all) {
    return '$done/$all months ✓';
  }

  @override
  String goalMonthly(String amount) {
    return '$amount a month';
  }

  @override
  String get goalProgress => 'Progress';

  @override
  String get goalLoading => 'Loading your goals';

  @override
  String get goalListFailed => 'Could not load your goals';

  @override
  String get goalListFailedHelp => 'Your goals are safe on this phone.';

  @override
  String get goalEmptyMonths => 'MONTHS';

  @override
  String get goalEmptyMonthsValue => '0/12';

  @override
  String get goalEmptySaved => 'SAVED';

  @override
  String get goalEmptyOnTrack => 'ON TRACK';

  @override
  String get goalEmptyTitle => 'No goals yet';

  @override
  String get goalEmptyText =>
      'Set a savings or investment goal and track it with linked bond payouts.';

  @override
  String get goalCreateFirst => '+ Create first goal';

  @override
  String get goalNew => 'New Goal';

  @override
  String get goalEdit => 'Edit goal';

  @override
  String get goalFormBand => 'YOUR GOAL';

  @override
  String get goalName => 'Goal name';

  @override
  String get goalNameHint => 'e.g. Emergency Fund';

  @override
  String goalNameCut(int most) {
    return 'Too long. Only $most characters fit, the rest was cut. Please check the end.';
  }

  @override
  String goalNameCount(int count, int most) {
    return '$count/$most';
  }

  @override
  String get goalStart => 'Start date';

  @override
  String get goalEnd => 'End date';

  @override
  String get goalMonth => 'Month';

  @override
  String get goalYear => 'Year';

  @override
  String goalMonthOf(String box) {
    return '$box, month';
  }

  @override
  String goalYearOf(String box) {
    return '$box, year';
  }

  @override
  String get goalAmount => 'Amount monthly';

  @override
  String get goalAmountHint => 'e.g. 10,000';

  @override
  String get goalAmountShort => 'Amount';

  @override
  String get goalTotalMonths => 'Total months';

  @override
  String goalTotalMonthsValue(int count, String months) {
    return '$count ($months)';
  }

  @override
  String get goalTarget => 'Target amount';

  @override
  String goalTargetValue(String amount) {
    return '$amount (Amount × months)';
  }

  @override
  String get goalAutomatic =>
      'Both calculated automatically. Nothing else to fill.';

  @override
  String get goalEndBeforeStart =>
      'End date: choose a month after the start date.';

  @override
  String goalNeededAndWrong(String needed, int wrong) {
    return '$needed, $wrong to correct';
  }

  @override
  String get goalCheckFields => 'Please check the marked fields';

  @override
  String get goalSame =>
      'You already have this goal, with the same name and dates.';

  @override
  String get goalSameHelp => 'Change the name or a date.';

  @override
  String get goalNotSaved => 'Could not save the goal';

  @override
  String get goalNotSavedHelp =>
      'Your typed values are still here. Nothing was cleared.';

  @override
  String get goalSave => 'Save goal';

  @override
  String get goalSaveChanges => 'Save changes';

  @override
  String get goalSaving => 'Saving…';

  @override
  String get goalWasSaved => 'Goal saved';

  @override
  String get goalWasChanged => 'Goal changed';

  @override
  String get goalSavedForMove => 'Goal saved and chosen for your move';

  @override
  String get goalMoveWaits => 'Your move is waiting';

  @override
  String get goalBackToMove => '← Back to Move to Portfolio';

  @override
  String get goalTitle => 'Goal';

  @override
  String get goalFailed => 'Could not load this goal';

  @override
  String get goalFailedHelp => 'Your data is safe on this phone.';

  @override
  String get goalMore => 'More for this goal';

  @override
  String get goalArchive => 'Archive goal';

  @override
  String get goalArchived => 'Goal archived';

  @override
  String get goalBack => 'Goal is back';

  @override
  String get goalNotArchived => 'Could not archive the goal. Please try again.';

  @override
  String get goalNotBack => 'Could not bring the goal back. Please try again.';

  @override
  String goalEarlierMissed(int count, String months) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count earlier months',
      one: '1 earlier month',
    );
    return '$_temp0, then $months';
  }

  @override
  String goalStartsIn(String month) {
    return 'starts in $month';
  }

  @override
  String goalMonthsDone(int done, int all) {
    return '$done of $all months completed';
  }

  @override
  String get goalTable => 'Month by month';

  @override
  String goalLegend(
    String invested,
    String returns,
    String less,
    String toGo,
    String done,
  ) {
    return '$invested and $returns count together. $less: the month is over and below the target. $toGo: this month is still open. $done: the month reached its target.';
  }

  @override
  String get goalInvested => 'Invested';

  @override
  String get goalReturns => 'Returns';

  @override
  String get goalLess => 'less';

  @override
  String get goalToGo => 'to go';

  @override
  String get goalTargetHead => 'Target';

  @override
  String get goalRunning => 'Running Total';

  @override
  String get goalNothing => '—';

  @override
  String goalPlus(String amount) {
    return '+ $amount';
  }

  @override
  String goalBefore(String month) {
    return 'Before $month';
  }

  @override
  String goalAfter(String month) {
    return 'After $month';
  }

  @override
  String goalMoreMonths(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count more months',
      one: '1 more month',
    );
    return '$_temp0';
  }

  @override
  String goalSum(int count, int done) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count months',
      one: '1 month',
    );
    return '$_temp0 · $done completed';
  }

  @override
  String get goalBonds => 'Linked Bonds';

  @override
  String get goalInterest => 'interest received';

  @override
  String goalOpenBond(String company) {
    return 'Open $company';
  }

  @override
  String get goalNoBonds => 'No bonds linked to this goal';

  @override
  String get goalNoBondsHelp =>
      'Link bonds from your portfolio so their payouts count toward this goal.';

  @override
  String get goalLinkBond => 'Link a bond';

  @override
  String get goalCopyBond => 'Copy company name and ISIN';

  @override
  String get goalBondCopied => 'Company name and ISIN copied';

  @override
  String get goalNotCopied => 'Could not copy. Please try again.';

  @override
  String get goalSyncFailed => 'Could not sync';

  @override
  String goalSyncFailedHelp(String day) {
    return 'The source did not answer. You see the last known facts from $day.';
  }

  @override
  String get goalSyncFailedFirst => 'The source did not answer.';
}
