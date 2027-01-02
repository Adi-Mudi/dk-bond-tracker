import 'package:app/core/network/generated/engine_api.dart' as engine;
import 'package:app/features/portfolio/domain/entities/payment.dart';

const _fields = {
  '/amount': PayField.amount,
  '/paymentType': PayField.type,
  '/creditDate': PayField.creditedOn,
  '/remarksChip': PayField.remark,
  '/note': PayField.note,
  '/exitDate': PayField.exitOn,
  '/liquidationProceeds': PayField.proceeds,
  '/exitReasonChip': PayField.reason,
  '/exitRemark': PayField.exitRemark,
};

/// The sentences of the engine (WORDS and the checks in limits.py). One that
/// is not here still stands at its box, without its reason.
const _reasons = {
  'is missing': Refusal.missing,
  'is above 0': Refusal.notAboveZero,
  'is too high': Refusal.tooLarge,
  'is not after today': Refusal.inFuture,
  'is not before the day of the purchase': Refusal.beforePurchase,
  'is before a payment that is saved already': Refusal.beforeSavedPayment,
  'fits only when more than the interest came': Refusal.noPrincipal,
  'is less than the interest of this payout': Refusal.belowInterest,
  'is less than the principal of this bond': Refusal.belowPrincipal,
  'is more than the principal of this bond': Refusal.abovePrincipal,
  'is a maturity redemption: the full principal came with the last payout':
      Refusal.onlyMaturity,
};

/// What the engine says about the boxes of Edit Payment; empty when it says
/// nothing about a box.
Map<PayField, Refusal> refusedFields(engine.Problem? problem) => {
  for (final one in problem?.errors ?? const <engine.ProblemErrorsItem>[])
    ?_fields[one.field]: _reasons[one.message] ?? Refusal.other,
};
