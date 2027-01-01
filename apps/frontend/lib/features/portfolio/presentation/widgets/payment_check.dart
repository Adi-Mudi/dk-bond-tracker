import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/typed_amount.dart';
import 'package:app/features/portfolio/presentation/state/payment_draft.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_words.dart';
import 'package:app/l10n/app_localizations.dart';

/// What is missing or wrong in the form.
class PaymentCheck {
  const PaymentCheck(
    this.words,
    this.month,
    this.draft, {
    required this.today,
    required this.money,
    this.refused = const {},
  });

  final AppLocalizations words;
  final PaymentMonth month;
  final PaymentDraft draft;
  final DateTime today;
  final Money money;

  /// What the engine refused at the last save.
  final Map<PayField, Refusal> refused;

  List<PayField> get wanted => draft.isExit
      ? const [
          PayField.type,
          PayField.exitOn,
          PayField.proceeds,
          PayField.reason,
          PayField.exitRemark,
        ]
      : const [
          PayField.amount,
          PayField.type,
          PayField.creditedOn,
          PayField.remark,
          PayField.note,
        ];

  bool isEmpty(PayField field) => switch (field) {
    PayField.amount => draft.amount.trim().isEmpty,
    PayField.type || PayField.note => false,
    PayField.creditedOn => draft.creditedOn == null,
    PayField.remark => draft.remark == null,
    PayField.exitOn => draft.exitOn == null,
    PayField.proceeds => draft.proceeds.trim().isEmpty,
    PayField.reason => draft.exitReason == null,
    PayField.exitRemark => draft.exitRemark.trim().isEmpty,
  };

  String? mistake(PayField field) => switch (field) {
    PayField.amount => switch (readAmount(draft.amount).problem) {
      final problem? => words.amountProblem(problem, words.portfolioAmount),
      null => null,
    },
    PayField.proceeds => switch (readAmount(draft.proceeds).problem) {
      final problem? => words.amountProblem(problem, words.portfolioProceeds),
      null => null,
    },
    PayField.creditedOn => _dayMistake(draft.creditedOn, nameOf(field)),
    PayField.exitOn => _dayMistake(draft.exitOn, nameOf(field)),
    _ => null,
  };

  String? _dayMistake(DateTime? day, String name) => day == null
      ? null
      : switch (checkDay(day, purchasedOn: month.purchasedOn, today: today)) {
          DayProblem.inFuture => words.portfolioInFuture(name),
          DayProblem.beforePurchase => words.portfolioBeforePurchase(
            name,
            plainDay(month.purchasedOn),
          ),
          null => null,
        };

  String nameOf(PayField field) => switch (field) {
    PayField.amount => words.portfolioAmountInBank,
    PayField.type => words.portfolioPaymentType,
    PayField.creditedOn => words.portfolioCreditDate,
    PayField.remark => words.portfolioRemarks,
    PayField.note => words.portfolioNote,
    PayField.exitOn => words.portfolioExitDate,
    PayField.proceeds => words.portfolioProceeds,
    PayField.reason => words.portfolioExitReason,
    PayField.exitRemark => words.portfolioExitRemark,
  };

  /// The reason of the engine, in the words of the app.
  String? refusal(PayField field) => switch (refused[field]) {
    null => null,
    Refusal.missing => words.needed,
    Refusal.notAboveZero => words.portfolioNotAboveZero(_short(field)),
    Refusal.tooLarge => words.portfolioTooLarge(_short(field)),
    Refusal.inFuture => words.portfolioInFuture(nameOf(field)),
    Refusal.beforePurchase => words.portfolioBeforePurchase(
      nameOf(field),
      plainDay(month.purchasedOn),
    ),
    Refusal.beforeSavedPayment => words.portfolioBeforeSaved(nameOf(field)),
    Refusal.noPrincipal => words.portfolioNoPrincipalIn,
    Refusal.belowInterest => words.portfolioBelowInterest(
      money(switch (month.planned) {
        final planned? when draft.tds => planned.netMinor,
        final planned? => planned.grossMinor,
        null => 0,
      }),
    ),
    Refusal.belowPrincipal => words.portfolioBelowPrincipal(
      money(month.principalMinor),
    ),
    Refusal.abovePrincipal => words.portfolioTooHigh(
      money(month.principalMinor),
    ),
    Refusal.onlyMaturity => words.portfolioOnlyMaturity,
    Refusal.other => words.portfolioDoesNotFit(nameOf(field)),
  };

  String _short(PayField field) =>
      field == PayField.amount ? words.portfolioAmount : nameOf(field);

  /// Nothing is missing or wrong, as far as the app can see.
  bool get isRight => !wanted.any(_isWrong);

  bool _isWrong(PayField field) => isEmpty(field) || mistake(field) != null;

  /// In the order of the form.
  List<PayField> get open => [
    for (final field in wanted)
      if (_isWrong(field) || refused.containsKey(field)) field,
  ];
}
