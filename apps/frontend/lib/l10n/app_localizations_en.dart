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
  String watchEnded(String date) {
    return 'Ended $date';
  }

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
  String moveMaximum(String amount) {
    return 'Maximum $amount for one company. You cannot enter more.';
  }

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
  String get portfolioTabHoldings => 'Holdings';

  @override
  String portfolioTabHoldingsCount(int count) {
    return 'Holdings $count';
  }

  @override
  String get portfolioTabPayouts => 'Payout Details';

  @override
  String get portfolioAllHoldings => 'All Holdings';

  @override
  String get portfolioDanger => 'Danger';

  @override
  String get portfolioOnGoing => 'On-going';

  @override
  String get portfolioMaturing => 'Maturing';

  @override
  String get portfolioMatured => 'Matured';

  @override
  String get portfolioMaturingOrMatured => 'Maturing / Matured';

  @override
  String portfolioChip(String name, int count) {
    return '$name $count';
  }

  @override
  String portfolioShowing(int shown, int all) {
    return 'Showing $shown of $all';
  }

  @override
  String get portfolioFilter => 'Filter';

  @override
  String portfolioFilterOn(int count) {
    return 'Filter, $count chosen';
  }

  @override
  String get portfolioSearchPage => 'Search this page';

  @override
  String get portfolioSearchHint => 'Company, ISIN, broker or goal';

  @override
  String get portfolioCloseSearch => 'Close search';

  @override
  String get portfolioSort => 'Sort';

  @override
  String get portfolioSortSoon => 'Sort: coming soon';

  @override
  String get portfolioClearAll => 'Clear all';

  @override
  String portfolioTakeAway(String name) {
    return 'Take the filter $name away';
  }

  @override
  String get portfolioFilterHelp => 'You can choose more than one.';

  @override
  String get portfolioFilterState => 'State';

  @override
  String get portfolioFilterPayment => 'Payment';

  @override
  String get portfolioFilterPayout => 'Payout';

  @override
  String get portfolioFilterGoal => 'Goal';

  @override
  String get portfolioFilterBroker => 'Broker';

  @override
  String get portfolioToEnter => 'To enter';

  @override
  String get portfolioNothingToEnter => 'Nothing to enter';

  @override
  String get portfolioNoGoal => 'No goal';

  @override
  String get portfolioNoBroker => 'No broker';

  @override
  String portfolioShowBonds(int shown, int all) {
    return 'Show $shown of $all bonds';
  }

  @override
  String get portfolioNoneFound => 'No bond found';

  @override
  String portfolioNoneFoundFor(String query) {
    return 'No bond found for “$query”';
  }

  @override
  String get portfolioBothHide => 'Your search and your filter hide all bonds.';

  @override
  String get portfolioFilterHides => 'Your filter hides all bonds.';

  @override
  String get portfolioCheckSpelling =>
      'Check the spelling, or search by ISIN, broker or goal.';

  @override
  String get portfolioNoneInState => 'No bond has this state now.';

  @override
  String get portfolioShowAll => 'Show all bonds';

  @override
  String get portfolioEmptyTitle => 'No holdings in your portfolio yet';

  @override
  String get portfolioEmptyText =>
      'Add a bond to your Watchlist. After you buy it, move it to your Portfolio.';

  @override
  String get portfolioGoToWatchlist => 'Go to Watchlist';

  @override
  String get portfolioLoadFailed => 'Could not load your portfolio';

  @override
  String get portfolioLoading => 'Loading';

  @override
  String get portfolioDataSafe => 'Your data is safe on this phone.';

  @override
  String get portfolioSyncFailed => 'Could not sync';

  @override
  String portfolioSyncFailedHelp(String day) {
    return 'The source did not answer. You see the last known facts from $day.';
  }

  @override
  String get portfolioSyncFailedNoDay =>
      'The source did not answer. You see the last known facts.';

  @override
  String portfolioOpen(String company, String state) {
    return 'Open $company, $state';
  }

  @override
  String get portfolioCopyBoth => 'Copy company name and ISIN';

  @override
  String get portfolioCopyIsin => 'Copy ISIN';

  @override
  String get portfolioBothCopied => 'Company name and ISIN copied';

  @override
  String get portfolioIsinCopied => 'ISIN copied';

  @override
  String get portfolioCopyFailed => 'Could not copy. Please try again.';

  @override
  String get portfolioSecuredNcd => 'Secured NCD';

  @override
  String get portfolioSecuredBond => 'Secured bond';

  @override
  String get portfolioUnsecuredNcd => 'Unsecured NCD';

  @override
  String get portfolioUnsecuredBond => 'Unsecured bond';

  @override
  String get portfolioNcd => 'NCD';

  @override
  String get portfolioBond => 'bond';

  @override
  String get portfolioMissedPayout => 'Missed payout';

  @override
  String get portfolioRatingLowered => 'Rating lowered';

  @override
  String get portfolioInvestedLabel => 'INVESTED';

  @override
  String get portfolioMissedLabel => 'MISSED PAYOUT';

  @override
  String get portfolioNextLabel => 'NEXT PAYOUT';

  @override
  String get portfolioLastLabel => 'LAST PAYOUT';

  @override
  String get portfolioNotKnown => '—';

  @override
  String portfolioAgencyRating(String agency, String rating) {
    return '$agency $rating';
  }

  @override
  String get portfolioMatrix => 'Cashflow Matrix';

  @override
  String portfolioBonds(int count, String shown) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$shown bonds',
      one: '1 bond',
    );
    return '$_temp0';
  }

  @override
  String get portfolioYear => 'Year';

  @override
  String portfolioCalendarYear(String year) {
    return 'CY $year';
  }

  @override
  String get portfolioMatrixHelp =>
      'Amounts under Due and Scheduled are expected, after TDS. Tap one to enter what you got.';

  @override
  String get portfolioDimHelp => 'Dim: you did not own the bond in this month.';

  @override
  String get portfolioIssuerColumn => 'Issuer / ISIN';

  @override
  String get portfolioTotalInflow => 'TOTAL INFLOW';

  @override
  String portfolioTdsOf(String amount) {
    return 'TDS $amount';
  }

  @override
  String portfolioDueOf(String amount) {
    return '+ $amount due';
  }

  @override
  String portfolioCellDue(String day) {
    return 'Due $day';
  }

  @override
  String portfolioCellScheduled(String day) {
    return 'Scheduled $day';
  }

  @override
  String portfolioCellPaid(String amount) {
    return '✓ $amount';
  }

  @override
  String portfolioCellBought(String day) {
    return 'Bought $day';
  }

  @override
  String portfolioCellBoughtTwoLines(String day) {
    return 'Bought\n$day';
  }

  @override
  String get portfolioNoPayout => 'No payout';

  @override
  String get portfolioNotForMe => 'Not for me';

  @override
  String portfolioCellOf(String company, String month) {
    return '$company, $month';
  }

  @override
  String portfolioCellNotOwned(String company, String month) {
    return '$company, $month: not your bond';
  }

  @override
  String get portfolioSyncBond => 'Sync this bond';

  @override
  String get portfolioSynced => 'Synced. Nothing changed.';

  @override
  String get portfolioSyncedChanged =>
      'Synced. The facts of this bond changed.';

  @override
  String get portfolioGoalBack => 'Goal';

  @override
  String get portfolioGoalLabel => 'GOAL';

  @override
  String portfolioSavedSoFar(String amount) {
    return 'Saved so far $amount';
  }

  @override
  String get portfolioAttachGoal => 'Attach to goal…';

  @override
  String get portfolioLinkOnce => 'Once linked, the goal cannot be changed.';

  @override
  String get portfolioNoOpenGoal =>
      'No open goal. Create one first, then link it here.';

  @override
  String get portfolioGoToGoals => 'Go to Goals';

  @override
  String portfolioGoalMonths(String name, String from, String to) {
    return '$name · $from to $to';
  }

  @override
  String portfolioLinkAsk(String company, String goal) {
    return 'Link $company to $goal?';
  }

  @override
  String get portfolioLinkYes => 'Link to goal';

  @override
  String get portfolioLinking => 'Linking…';

  @override
  String get portfolioLinked => 'Linked to goal';

  @override
  String get portfolioLinkFailed => 'Could not link the goal';

  @override
  String get portfolioNothingChanged => 'Nothing was changed.';

  @override
  String get portfolioNoChangeLater => 'It cannot be changed later.';

  @override
  String get portfolioGoalArchived => 'Archived';

  @override
  String get portfolioGoalCompleted => 'Completed';

  @override
  String get portfolioGoalBehind => 'Behind';

  @override
  String get portfolioGoalDueSoon => 'Due Soon';

  @override
  String get portfolioGoalOnTrack => 'On Track';

  @override
  String get portfolioReturnsLabel => 'RETURNS OVERVIEW';

  @override
  String portfolioXirr(String percent) {
    return 'XIRR $percent';
  }

  @override
  String get portfolioInvested => 'Invested';

  @override
  String get portfolioReceived => 'Received';

  @override
  String portfolioReturned(String percent) {
    return '$percent% returned';
  }

  @override
  String portfolioStillToGet(String amount) {
    return 'Still to get back: $amount';
  }

  @override
  String get portfolioXirrHelp =>
      'XIRR is your return per year, from all your amounts and their dates.';

  @override
  String get portfolioRatingLabel => 'RATING';

  @override
  String get portfolioNotLowered => 'Not lowered';

  @override
  String get portfolioRatingNow => 'Rating now';

  @override
  String get portfolioSincePurchase => 'Since your purchase';

  @override
  String portfolioLoweredBy(String agency) {
    return '$agency lowered it';
  }

  @override
  String portfolioFallFromToIn(String from, String to, String month) {
    return '$from to $to in $month';
  }

  @override
  String portfolioFallFromTo(String from, String to) {
    return '$from to $to';
  }

  @override
  String portfolioFallToIn(String to, String month) {
    return 'to $to in $month';
  }

  @override
  String portfolioFallTo(String to) {
    return 'to $to';
  }

  @override
  String get portfolioOtherAgencies => 'Other agencies';

  @override
  String get portfolioNoOtherRating => 'No other rating';

  @override
  String get portfolioLowerRisk =>
      'A lower rating means more risk for your money.';

  @override
  String get portfolioRatingGood =>
      'The rating is as good as on the day you bought, or better.';

  @override
  String get portfolioAgenciesDiffer =>
      'Agencies differ: the lowest rating counts.';

  @override
  String get portfolioInterestLabel => 'INTEREST YOU WILL GET';

  @override
  String get portfolioEachPayout => 'Each payout';

  @override
  String get portfolioBeforeTds => 'Interest before TDS';

  @override
  String get portfolioTdsRow => 'TDS (10% of the interest)';

  @override
  String portfolioMinus(String amount) {
    return '− $amount';
  }

  @override
  String get portfolioAfterTds => 'Interest after TDS';

  @override
  String get portfolioPrincipalRow => 'Principal';

  @override
  String get portfolioYouGet => 'You get, interest and principal';

  @override
  String get portfolioNext12 => 'Next 12 months';

  @override
  String get portfolioNumberOfPayouts => 'Number of payouts';

  @override
  String get portfolioAllTogether => 'Interest after TDS, all together';

  @override
  String portfolioOnlyInterest(String amount, String day) {
    return 'This is only interest. Your principal of $amount comes back on $day.';
  }

  @override
  String portfolioOnlyInterestNoEnd(String amount) {
    return 'This is only interest. This bond has no end date, so your principal of $amount has no fixed day.';
  }

  @override
  String get portfolioPurchaseLabel => 'YOUR PURCHASE';

  @override
  String get portfolioQuantity => 'Purchased Quantity';

  @override
  String get portfolioInvestedAmount => 'Invested Amount';

  @override
  String get portfolioPurchaseDate => 'Purchase Date';

  @override
  String get portfolioBrokerRef => 'Demat / Broker Ref';

  @override
  String get portfolioWatchBroker => 'Broker in the Watchlist';

  @override
  String get portfolioFactsLabel => 'INSTRUMENT FACTS';

  @override
  String get portfolioListed => 'Listed';

  @override
  String get portfolioOnExchanges => 'NSE / BSE';

  @override
  String portfolioDaySt(int day) {
    return '${day}st';
  }

  @override
  String portfolioDayNd(int day) {
    return '${day}nd';
  }

  @override
  String portfolioDayRd(int day) {
    return '${day}rd';
  }

  @override
  String portfolioDayTh(int day) {
    return '${day}th';
  }

  @override
  String get portfolioNoEndDate => 'No end date';

  @override
  String get portfolioMonthsLeft => 'Months left';

  @override
  String portfolioMonths(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count months',
      one: '1 month',
    );
    return '$_temp0';
  }

  @override
  String portfolioDays(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count days',
      one: '1 day',
    );
    return '$_temp0';
  }

  @override
  String get portfolioPayoutsReceived => 'Payouts received';

  @override
  String portfolioCountOf(int count, int all) {
    return '$count of $all';
  }

  @override
  String get portfolioPayoutsDue => 'Payouts due';

  @override
  String portfolioOneDue(String day) {
    return '1 · $day';
  }

  @override
  String portfolioManyDue(int count, String day) {
    return '$count since $day';
  }

  @override
  String get portfolioPending => 'Pending payouts';

  @override
  String get portfolioPaymentsLabel => 'PAYMENTS';

  @override
  String get portfolioPaymentsHelp =>
      'Scheduled first, then the latest payment, then the older ones. Tap a line to open the payment. Amounts under Scheduled are expected, after TDS.';

  @override
  String get portfolioScheduled => 'Scheduled';

  @override
  String get portfolioDue => 'Due';

  @override
  String get portfolioLatest => 'Latest';

  @override
  String portfolioPaid(String amount) {
    return 'Paid $amount';
  }

  @override
  String get portfolioEnterPayment => 'Enter payment';

  @override
  String get portfolioNothingPlanned =>
      'No payout is planned for this bond. Tap \"Sync this bond\" to look again.';

  @override
  String portfolioShowOlder(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'Show $count older payments',
      one: 'Show 1 older payment',
    );
    return '$_temp0';
  }

  @override
  String get portfolioCellSelected => 'Cell selected:';

  @override
  String get portfolioPaymentOpened => 'Payment:';

  @override
  String portfolioCompanyMonth(String company, String month) {
    return '$company · $month';
  }

  @override
  String portfolioPaymentTitle(String month) {
    return 'Payment · $month';
  }

  @override
  String portfolioEditTitle(String month) {
    return 'Edit Payment · $month';
  }

  @override
  String portfolioExpectedTitle(String month) {
    return 'Expected payout · $month';
  }

  @override
  String portfolioNoPayoutIn(String month) {
    return 'No payout in $month';
  }

  @override
  String get portfolioPaymentFailed => 'Could not load this payment';

  @override
  String get portfolioSavedNoChange => 'Saved. It cannot be changed.';

  @override
  String get portfolioPaymentNoChange =>
      'Saved. A saved payment cannot be changed.';

  @override
  String portfolioSellerGotIt(String bought, String day) {
    return 'You bought this bond on $bought. The payout of $day went to the seller. It counts as ₹ 0, and the bond is not in Danger because of it.';
  }

  @override
  String get portfolioAmountReceived => 'Amount received';

  @override
  String get portfolioPaymentType => 'Payment type';

  @override
  String get portfolioTds => 'TDS';

  @override
  String get portfolioTotalBeforeTds => 'Total before TDS';

  @override
  String get portfolioCreditDate => 'Credit Date';

  @override
  String get portfolioRemarks => 'Remarks';

  @override
  String get portfolioNote => 'Note';

  @override
  String get portfolioExitDate => 'Exit Date';

  @override
  String get portfolioProceeds => 'Liquidation Proceeds';

  @override
  String get portfolioExitReason => 'Exit reason';

  @override
  String get portfolioExitRemark => 'Exit Remark';

  @override
  String get portfolioCorrect => 'Correct a payment';

  @override
  String get portfolioCorrectHelp => 'The old value stays in the history';

  @override
  String get portfolioPaysMonthly => 'This bond pays every month.';

  @override
  String get portfolioPaysQuarterly => 'This bond pays every 3 months.';

  @override
  String get portfolioPaysHalfYearly => 'This bond pays every 6 months.';

  @override
  String get portfolioPaysAnnual => 'This bond pays once a year.';

  @override
  String get portfolioPaysAtEnd => 'This bond pays only at the end.';

  @override
  String get portfolioNextAfter => 'NEXT PAYOUT AFTER THIS MONTH';

  @override
  String get portfolioAfterTdsNote => 'After TDS.';

  @override
  String get portfolioNoLater => 'No later payout.';

  @override
  String portfolioEnterOf(String month) {
    return 'Enter the payment of $month';
  }

  @override
  String get portfolioEndedEarly => 'The bond ended early';

  @override
  String portfolioCycleScheduled(int number, String day) {
    return 'Cycle $number · Scheduled $day';
  }

  @override
  String portfolioCycleAmounts(int number, String gross, String net) {
    return 'Cycle $number · Scheduled Gross $gross · Expected Net $net';
  }

  @override
  String get portfolioEarlyHintTitle => 'No money this month?';

  @override
  String get portfolioEarlyHint =>
      'It may have come early. Check last month in your bank, and enter that day as Credit Date.';

  @override
  String portfolioPrincipalOf(String amount) {
    return '$amount principal';
  }

  @override
  String get portfolioFewRupees =>
      'The bank can pay a few rupees more or less.';

  @override
  String get portfolioAlreadyGot => 'I already got this payment';

  @override
  String get portfolioExitBand => 'EARLY EXIT';

  @override
  String get portfolioPaymentBand => 'PAYMENT';

  @override
  String get portfolioNoteBand => 'NOTE';

  @override
  String get portfolioAmountInBank => 'Amount you see in bank';

  @override
  String get portfolioAmountHint => 'e.g. 720';

  @override
  String get portfolioProceedsHint => 'e.g. 98,500';

  @override
  String get portfolioDayHint => 'Choose, e.g. 15 Dec 2026';

  @override
  String get portfolioExitRemarkHint => 'Why did the bond end early?';

  @override
  String portfolioSuggestNet(String amount) {
    return 'After TDS $amount';
  }

  @override
  String portfolioSuggestGross(String amount) {
    return 'Without TDS $amount';
  }

  @override
  String get portfolioSuggestHelp =>
      'Tap a suggestion, or type the amount of your bank statement.';

  @override
  String get portfolioFirstSmaller =>
      'This is the first payout after your purchase. It can be smaller than expected.';

  @override
  String get portfolioTdsHelp => '10% of the interest, or none';

  @override
  String get portfolioTdsOn => '10%';

  @override
  String get portfolioTdsOff => '0%';

  @override
  String get portfolioTypeGross => 'Gross interest';

  @override
  String get portfolioTypeBoth => 'Interest + Principal';

  @override
  String get portfolioTypePrincipal => 'Principal only';

  @override
  String get portfolioTypeMaturity => 'Maturity redemption';

  @override
  String get portfolioTypeExit => 'Early exit';

  @override
  String portfolioTypeAmount(String type, String amount) {
    return '$type  $amount';
  }

  @override
  String get portfolioYourChoice => 'Your choice';

  @override
  String get portfolioMatched => 'Matched from amount';

  @override
  String get portfolioNoMatch => 'No match, please choose';

  @override
  String get portfolioEnterFirst => 'Enter the amount first.';

  @override
  String get portfolioEnterNumber =>
      'Enter the amount in numbers, more than 0.';

  @override
  String get portfolioNoPrincipalIn =>
      'There is no principal in this amount, only the interest. Choose \"Interest after TDS\" or \"Gross interest\".';

  @override
  String portfolioTooHigh(String amount) {
    return 'This is more than the principal of this bond, $amount. Check the amount or choose another payment type.';
  }

  @override
  String portfolioBelowPrincipal(String amount) {
    return 'This amount is smaller than the principal $amount. Did the bank pay only a part? Choose \"Interest + Principal\".';
  }

  @override
  String portfolioBelowInterest(String amount) {
    return 'This amount is smaller than the interest $amount. Check the amount or choose another payment type.';
  }

  @override
  String get portfolioBreakdown => 'BREAKDOWN';

  @override
  String get portfolioNotPlanned => 'Principal was not planned';

  @override
  String get portfolioReconciled => 'Reconciled';

  @override
  String portfolioMorePlanned(String amount) {
    return '$amount more than planned';
  }

  @override
  String portfolioLessPlanned(String amount) {
    return '$amount less than planned';
  }

  @override
  String get portfolioPartInterest => 'Interest';

  @override
  String get portfolioPartTds => 'TDS (10%)';

  @override
  String get portfolioPartTotal => 'Total';

  @override
  String get portfolioTdsOnly =>
      'TDS applies to interest only, never on principal.';

  @override
  String portfolioInterestMore(String amount) {
    return 'Interest: $amount more than planned.';
  }

  @override
  String portfolioInterestLess(String amount) {
    return 'Interest: $amount less than planned.';
  }

  @override
  String portfolioPaysBackOn(String day) {
    return 'This bond pays its principal back on $day. Did it end early? Then choose \"Early exit\".';
  }

  @override
  String get portfolioPaysBackNoDay =>
      'This bond pays its principal back on no fixed day. Did it end early? Then choose \"Early exit\".';

  @override
  String portfolioScheduledOn(String day) {
    return 'Scheduled $day';
  }

  @override
  String portfolioOnTheDay(String day) {
    return 'Scheduled $day · on the day';
  }

  @override
  String portfolioDaysLate(int count, String day) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'Scheduled $day · $count days late',
      one: 'Scheduled $day · 1 day late',
    );
    return '$_temp0';
  }

  @override
  String portfolioDaysEarly(int count, String day) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'Scheduled $day · $count days early',
      one: 'Scheduled $day · 1 day early',
    );
    return '$_temp0';
  }

  @override
  String get portfolioOnTime => 'On time';

  @override
  String get portfolioLateHoliday => 'Late — bank holiday';

  @override
  String get portfolioLateOther => 'Late — other';

  @override
  String get portfolioTdsAdjusted => 'TDS adjusted';

  @override
  String get portfolioOther => 'Other';

  @override
  String get portfolioMarketSale => 'Secondary Market Sale';

  @override
  String get portfolioIssuerCall => 'Issuer Call Option';

  @override
  String get portfolioPutExercised => 'Put Exercised';

  @override
  String portfolioChosen(String name) {
    return '✓ $name';
  }

  @override
  String get portfolioExitHelp =>
      'After this the bond is finished. Later planned payouts go away. The company is free for a new bond.';

  @override
  String portfolioLength(int count, int max) {
    return '$count/$max';
  }

  @override
  String portfolioNeededAndWrong(int count, int wrong) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count details still needed, $wrong to correct',
      one: '1 detail still needed, $wrong to correct',
    );
    return '$_temp0';
  }

  @override
  String get portfolioCheckMarked => 'Please check the marked fields';

  @override
  String portfolioNotNumber(String name) {
    return '$name: use only numbers and a point, for example 2,00,000.';
  }

  @override
  String portfolioNotAboveZero(String name) {
    return '$name: enter more than 0.';
  }

  @override
  String portfolioTwoDecimals(String name) {
    return '$name: use at most 2 decimals, for example 1,500.50.';
  }

  @override
  String portfolioTooLarge(String name) {
    return '$name: too large. Check it.';
  }

  @override
  String get portfolioAmount => 'Amount';

  @override
  String portfolioInFuture(String name) {
    return '$name: this day is in the future.';
  }

  @override
  String portfolioBeforePurchase(String name, String day) {
    return '$name: enter $day, the day of your purchase, or a later day.';
  }

  @override
  String portfolioBeforeSaved(String name) {
    return '$name: a later payment is saved already. Choose a later day.';
  }

  @override
  String get portfolioOnlyMaturity =>
      'The full principal came with the last payout. Choose \"Maturity redemption\".';

  @override
  String portfolioDoesNotFit(String name) {
    return '$name: this value does not fit. Check it.';
  }

  @override
  String get portfolioSavePayment => 'Save payment';

  @override
  String get portfolioSaving => 'Saving…';

  @override
  String portfolioSaveAsk(String amount, String month) {
    return 'Save $amount for $month?';
  }

  @override
  String get portfolioPaymentSaved => 'Payment saved';

  @override
  String get portfolioSaveFailed => 'Could not save the payment';

  @override
  String get portfolioSaveFailedHelp =>
      'Your typed values are still here. Nothing was cleared.';

  @override
  String get portfolioNothingInBank => 'Nothing in your bank?';

  @override
  String portfolioSellerCanGet(String day) {
    return 'You bought on $day. Just before a payout, the seller can still get it.';
  }

  @override
  String get portfolioNotForMeButton => 'Not for me, the seller got it';

  @override
  String portfolioNotForMeAsk(String month) {
    return 'Not for me: payout of $month?';
  }

  @override
  String get portfolioNotForMeHelp =>
      'The seller got this payout. It counts as ₹ 0 for you.';

  @override
  String get portfolioNotForMeYes => 'Save as Not for me';

  @override
  String get portfolioNotForMeSaved => 'Saved: Not for me';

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
  String get goalSyncFailed => 'Could not sync';

  @override
  String goalSyncFailedHelp(String day) {
    return 'The source did not answer. You see the last known facts from $day.';
  }

  @override
  String get goalSyncFailedFirst => 'The source did not answer.';

  @override
  String moveYieldAndBroker(String yield, String broker) {
    return '$yield% · Broker: $broker';
  }

  @override
  String moveBrokerOnly(String broker) {
    return 'Broker: $broker';
  }

  @override
  String get moveQuantityHint => 'e.g. 100';

  @override
  String get moveAmountHint => 'e.g. 1,00,000';

  @override
  String moveMaximumBeside(String amount) {
    return 'Maximum $amount';
  }

  @override
  String get moveBrokerHint => 'e.g. Zerodha-Kite';

  @override
  String moveBrokerOffer(String broker) {
    return 'From your Watchlist: $broker';
  }

  @override
  String get movePurchaseTooEarly =>
      'Purchase Date: enter a day from 1 Jan 1990 on.';

  @override
  String moveBondEnded(String day) {
    return 'Purchase Date: the bond ended on $day.';
  }

  @override
  String get moveDayBand => 'INTEREST CREDIT DAY';

  @override
  String get moveDay => 'Day of the month';

  @override
  String get moveDayFromWebsites =>
      'From the bond websites. Tap the pencil if your broker tells another day.';

  @override
  String get moveDayOwn =>
      'Your own day from the Watchlist. Tap the pencil if your broker tells another day.';

  @override
  String get moveDayUnknown =>
      'No website tells this day. Tap the pencil to enter it.';

  @override
  String get moveDayBox => 'Day of the month, 1 to 31';

  @override
  String get moveDayHint => 'e.g. 15';

  @override
  String moveDayWebsite(String day) {
    return 'Website: $day';
  }

  @override
  String get moveDayNotKnown => 'Website: not known';

  @override
  String get moveDayLeaveEmpty => 'Leave it empty';

  @override
  String get moveGoalBand => 'LINK TO GOAL';

  @override
  String get moveUpdateGoals => 'Update goals →';

  @override
  String moveGoalClosed(String name) {
    return '$name is finished or archived. Choose another goal, or leave it empty.';
  }

  @override
  String get moveGoalHelp =>
      'If your goal already exists, pick it here. Need a new or changed goal? Tap Update goals. What you typed here stays, and you come back here.';

  @override
  String moveGoalLinked(String goal) {
    return 'It will be linked to your goal $goal.';
  }

  @override
  String moveAsk(String company) {
    return 'Move $company to Portfolio?';
  }

  @override
  String get moveBusy => 'Moving…';

  @override
  String get moveDone => 'Moved to Portfolio';

  @override
  String get moveFailed => 'Could not move the bond';

  @override
  String movePayoutsBar(String company) {
    return 'Move to Portfolio: $company';
  }

  @override
  String get movePayoutsTitle => 'Did you get these payouts?';

  @override
  String movePayoutsSince(int count, String day) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other:
          'You bought this bond on $day. Since then it should have paid $count times. The amounts are expected, after TDS.',
      one:
          'You bought this bond on $day. Since then it should have paid 1 time. The amounts are expected, after TDS.',
    );
    return '$_temp0';
  }

  @override
  String get movePayoutsCompare =>
      'Compare them with your bank statement. Change an amount that is different. Take the tick away if you did not get it.';

  @override
  String get moveTicksAway => 'Take all ticks away';

  @override
  String get moveTickAll => 'Tick all';

  @override
  String moveReceivedOn(String day) {
    return 'Received on $day';
  }

  @override
  String moveAmountOf(String day) {
    return 'Amount of $day';
  }

  @override
  String get moveAsExpected => 'As expected';

  @override
  String get moveAsExpectedFirst =>
      'As expected. The first one can be smaller.';

  @override
  String moveMoreExpected(String amount) {
    return '$amount more than expected';
  }

  @override
  String moveLessExpected(String amount) {
    return '$amount less than expected';
  }

  @override
  String get moveStaysDue => 'Stays Due';

  @override
  String get moveEnterAmount => 'Enter the amount, or take the tick away.';

  @override
  String get moveCheckAmount => 'Check this amount.';

  @override
  String moveReceivedCount(int count, int all) {
    return '$count of $all received';
  }

  @override
  String moveWithPayouts(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'Move with $count payouts',
      one: 'Move with 1 payout',
    );
    return '$_temp0';
  }

  @override
  String get moveWithoutPayouts => 'Move, add payouts later';

  @override
  String get settingsPrivacy => 'Privacy and Display';

  @override
  String get lockRow => 'Biometric authentication';

  @override
  String get lockRowHelp => 'Fingerprint, face or phone PIN.';

  @override
  String lockPausedUntil(String time) {
    return 'Paused until $time';
  }

  @override
  String get lockResume => 'Resume now';

  @override
  String get lockOffNote =>
      'App lock is off. Anyone who holds your unlocked phone can open the app and see your bonds and amounts.';

  @override
  String get lockOffQuestion => 'Turn off the app lock?';

  @override
  String get lockPause => 'Pause';

  @override
  String get lockPauseHelp =>
      'For some hours, at most 24. Comes back by itself.';

  @override
  String get lockOff => 'Turn off';

  @override
  String get lockOffHelp => 'Stays off until you turn it on yourself.';

  @override
  String get lockPauseTitle => 'Pause the app lock';

  @override
  String get lockPauseHow => 'How long? Then it comes back by itself.';

  @override
  String lockHours(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count hours',
      one: '1 hour',
    );
    return '$_temp0';
  }

  @override
  String get lockCustom => 'Custom';

  @override
  String get lockHoursField => 'Hours';

  @override
  String get lockMinutesField => 'Minutes';

  @override
  String get lockHoursUnit => 'hours';

  @override
  String get lockMinutesUnit => 'min';

  @override
  String get lockLongest => 'At most 24 hours';

  @override
  String lockPauseUntil(String time) {
    return 'Pause until $time';
  }

  @override
  String get lockOffFirst =>
      'The app will open without fingerprint or PIN, also after a restart.';

  @override
  String get lockOffSecond =>
      'Anyone who holds your unlocked phone can see your bonds and amounts.';

  @override
  String get lockOffThird =>
      'It does not come back by itself. You can turn it on here at any time.';

  @override
  String get lockKeep => 'Keep the lock';

  @override
  String get lockAskPause => 'Confirm to pause the app lock';

  @override
  String get lockAskOff => 'Confirm to turn the app lock off';

  @override
  String get lockAskOn => 'Confirm to turn the app lock on';

  @override
  String get lockIsPaused => 'App lock is paused';

  @override
  String get lockIsOff => 'App lock is off';

  @override
  String get lockIsOn => 'App lock is on';

  @override
  String get lockNoScreenLock => 'Set a screen lock on your phone first';

  @override
  String get lockNotChanged =>
      'Could not change the app lock. Please try again.';

  @override
  String get lockNotRead => 'Could not load the setting';
}
