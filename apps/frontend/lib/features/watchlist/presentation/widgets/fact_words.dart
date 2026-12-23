import 'package:intl/intl.dart';

import 'package:app/l10n/app_localizations.dart';

extension FactWords on AppLocalizations {
  String? issuerTypeName(String? type) => switch (type) {
    'corporate_bond' => issuerCorporateBond,
    'ncd' => issuerNcd,
    'sdi' => issuerSdi,
    'government' => issuerGovernment,
    'fd' => issuerFd,
    'nbfc' => issuerNbfc,
    _ => null,
  };

  String? agencyName(String? agency) => switch (agency) {
    'crisil' => agencyCrisil,
    'icra' => agencyIcra,
    'care' => agencyCare,
    'acuite' => agencyAcuite,
    'indiaRatings' => agencyIndiaRatings,
    'other' => agencyOther,
    _ => null,
  };

  String? payoutCycleName(String? cycle) => switch (cycle) {
    'monthly' => cycleMonthly,
    'quarterly' => cycleQuarterly,
    'halfYearly' => cycleHalfYearly,
    'annual' => cycleAnnual,
    'atMaturity' => cycleAtMaturity,
    _ => null,
  };

  String? listingStatusName(String? status) => switch (status) {
    'listed' => listingListed,
    'unlisted' => listingUnlisted,
    _ => null,
  };
}

String rupees(int minor) => NumberFormat(
  minor % 100 == 0 ? '₹#,##,##0' : '₹#,##,##0.00',
  'en_IN',
).format(minor / 100);

String percent(double value) => NumberFormat('0.00##', 'en_IN').format(value);

String dayWords(DateTime day) => DateFormat('dd MMM yyyy', 'en').format(day);
