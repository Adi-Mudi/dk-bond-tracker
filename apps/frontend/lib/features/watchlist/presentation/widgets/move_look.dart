import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/company_name.dart' show CompanyName;
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/presentation/state/move_draft.dart';
import 'package:app/l10n/app_localizations.dart';

/// The small grey text of the locked page.
final moveHint = AppText.caption.copyWith(color: AppColor.slate);

/// "5 Nov 2026", without a zero in front.
String plainDay(DateTime day) => '${day.day} ${monthWords(day)}';

/// An amount, or dots while the eye is closed.
String amountWords(AppLocalizations words, int minor, {required bool hidden}) =>
    hidden ? '₹\u00a0${words.amountDots}' : rupees(minor);

extension MoveWords on AppLocalizations {
  String moneySlip(MoneySlip slip) => switch (slip) {
    MoneySlip.notNumber => amountNotNumber,
    MoneySlip.notAboveZero => amountNotAboveZero,
    MoneySlip.tooManyDecimals => amountTooManyDecimals,
    MoneySlip.tooLarge => amountTooLarge,
  };

  String boxName(MoveBox box) => switch (box) {
    MoveBox.quantity => portfolioQuantity,
    MoveBox.amount => portfolioInvestedAmount,
    MoveBox.boughtOn => portfolioPurchaseDate,
    MoveBox.broker => portfolioBrokerRef,
    MoveBox.creditDay => factCreditDay,
  };

  /// Null where only the red line of the box speaks.
  String? boxSlip(BoxSlip slip, MoveDraft draft) => switch (slip) {
    BoxSlip.needed => needed,
    BoxSlip.quantityNotWhole => quantityNotWhole,
    BoxSlip.quantityOutOfRange => quantityOutOfRange,
    BoxSlip.amountNotNumber => amountNotNumber,
    BoxSlip.amountNotAboveZero => amountNotAboveZero,
    BoxSlip.amountTooManyDecimals => amountTooManyDecimals,
    BoxSlip.amountAboveMaximum => moveMaximum(rupees(draft.maximumMinor)),
    BoxSlip.dayInFuture => portfolioInFuture(portfolioPurchaseDate),
    BoxSlip.dayTooEarly => movePurchaseTooEarly,
    BoxSlip.bondEnded => moveBondEnded(plainDay(draft.facts.maturityDate!)),
    BoxSlip.creditDay => creditDayWrong,
    BoxSlip.refused => null,
  };
}

/// Company name and ISIN below each other, each with its copy sign.
class BondName extends StatelessWidget {
  const BondName(this.facts, {this.size = NameSize.card, super.key});

  final BondFacts facts;
  final NameSize size;

  @override
  Widget build(BuildContext context) => OverhangHost(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: AppSpace.xxs,
      children: [
        switch (facts.company) {
          final company? => CopyTag.company(company, facts.isin, size: size),
          null => CompanyName(
            AppLocalizations.of(context).companyMissing,
            style: AppText.messageStrong,
          ),
        },
        CopyTag.isin(facts.isin, size: size),
      ],
    ),
  );
}

/// A sentence with one part that stands out: a widget in place of a name.
Widget sentenceWith(
  String Function(String part) sentence,
  InlineSpan part, {
  required TextStyle style,
}) {
  const sign = '\uFFFC';
  final text = sentence(sign);
  final at = text.indexOf(sign);
  return Text.rich(
    TextSpan(
      children: [
        TextSpan(text: text.substring(0, at)),
        part,
        TextSpan(text: text.substring(at + 1)),
      ],
    ),
    style: style,
  );
}

/// "It will be linked to your goal Roof."
class LinkedGoal extends StatelessWidget {
  const LinkedGoal(this.goal, {super.key});

  final OpenGoal goal;

  @override
  Widget build(BuildContext context) => sentenceWith(
    AppLocalizations.of(context).moveGoalLinked,
    TextSpan(
      text: goal.name,
      style: const TextStyle(fontWeight: FontWeight.w700),
    ),
    style: AppText.body,
  );
}

/// The button without a line, under the full one.
class MoveLink extends StatelessWidget {
  const MoveLink(
    this.text, {
    required this.onTap,
    this.isFirst = false,
    super.key,
  });

  final String text;
  final VoidCallback? onTap;

  /// Gets the cursor when its window opens.
  final bool isFirst;

  @override
  Widget build(BuildContext context) => TextButton(
    style: TextButton.styleFrom(
      foregroundColor: AppColor.accent,
      minimumSize: const Size.square(AppSize.touch),
      padding: EdgeInsets.zero,
      tapTargetSize: MaterialTapTargetSize.shrinkWrap,
    ),
    autofocus: isFirst,
    onPressed: onTap,
    child: Text(text, style: AppText.button, textAlign: TextAlign.center),
  );
}
