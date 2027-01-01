import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/typed_amount.dart';
import 'package:app/features/portfolio/presentation/state/payment_draft.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_words.dart';
import 'package:app/l10n/app_localizations.dart';

/// What has to be filled in, in the order of the form.
enum PayField {
  amount,
  creditedOn,
  remark,
  exitOn,
  proceeds,
  reason,
  exitRemark;

  static const days = {creditedOn, exitOn};
}

/// What is missing or wrong in the form.
class PaymentCheck {
  const PaymentCheck(this.words, this.month, this.draft, {required this.today});

  final AppLocalizations words;
  final PaymentMonth month;
  final PaymentDraft draft;
  final DateTime today;

  List<PayField> get wanted => draft.isExit
      ? const [
          PayField.exitOn,
          PayField.proceeds,
          PayField.reason,
          PayField.exitRemark,
        ]
      : const [PayField.amount, PayField.creditedOn, PayField.remark];

  bool isEmpty(PayField field) => switch (field) {
    PayField.amount => draft.amount.trim().isEmpty,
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
    PayField.creditedOn => words.portfolioCreditDate,
    PayField.remark => words.portfolioRemarks,
    PayField.exitOn => words.portfolioExitDate,
    PayField.proceeds => words.portfolioProceeds,
    PayField.reason => words.portfolioExitReason,
    PayField.exitRemark => words.portfolioExitRemark,
  };

  bool get isRight => open.isEmpty;

  /// In the order of the form.
  List<PayField> get open => [
    for (final field in wanted)
      if (isEmpty(field) || mistake(field) != null) field,
  ];
}
