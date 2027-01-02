import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/typed_amount.dart';
import 'package:app/l10n/app_localizations.dart';

/// The names the app has for the choices of a payment.
extension PaymentWords on AppLocalizations {
  String paymentType(PaymentType type) => switch (type) {
    PaymentType.netInterest => portfolioAfterTds,
    PaymentType.grossInterest => portfolioTypeGross,
    PaymentType.interestAndPrincipal => portfolioTypeBoth,
    PaymentType.principal => portfolioTypePrincipal,
    PaymentType.maturity => portfolioTypeMaturity,
    PaymentType.earlyExit => portfolioTypeExit,
  };

  String remark(Remark remark) => switch (remark) {
    Remark.onTime => portfolioOnTime,
    Remark.lateBankHoliday => portfolioLateHoliday,
    Remark.lateOther => portfolioLateOther,
    Remark.tdsAdjusted => portfolioTdsAdjusted,
    Remark.other => portfolioOther,
  };

  String exitReason(ExitReason reason) => switch (reason) {
    ExitReason.marketSale => portfolioMarketSale,
    ExitReason.issuerCall => portfolioIssuerCall,
    ExitReason.putExercised => portfolioPutExercised,
    ExitReason.other => portfolioOther,
  };

  String amountProblem(AmountProblem problem, String name) => switch (problem) {
    AmountProblem.notNumber => portfolioNotNumber(name),
    AmountProblem.notAboveZero => portfolioNotAboveZero(name),
    AmountProblem.tooManyDecimals => portfolioTwoDecimals(name),
    AmountProblem.tooLarge => portfolioTooLarge(name),
  };
}
