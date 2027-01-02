import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/usecases/broker_names.dart';
import 'package:app/features/watchlist/presentation/state/move_draft.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/group_card.dart';
import 'package:app/features/watchlist/presentation/widgets/move_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/move_look.dart';
import 'package:app/l10n/app_localizations.dart';

/// YOUR PURCHASE: the four boxes that the move needs.
class PurchaseCard extends StatelessWidget {
  const PurchaseCard(
    this.draft, {
    required this.today,
    required this.hidden,
    super.key,
  });

  static const _longestBroker = 60;

  /// The calendar also takes a day that is too early: then the box says from
  /// which day on.
  static final _firstDay = DateTime(1900);

  final MoveDraft draft;
  final DateTime today;
  final bool hidden;

  Future<void> _chooseDay(BuildContext context) async {
    final last = DateTime(today.year, today.month, today.day);
    final chosen = await showDatePicker(
      context: context,
      initialDate: draft.boughtOn ?? last,
      currentDate: last,
      firstDate: _firstDay,
      lastDate: last,
    );
    if (chosen != null) {
      draft.buy(DateTime.utc(chosen.year, chosen.month, chosen.day));
    }
  }

  Widget _typed(
    AppLocalizations words,
    MoveBox box,
    TypedField field,
    BoxSlip? slip, {
    required String hint,
    String? beside,
    String? error,
    bool isNumber = false,
  }) => MoveFrame(
    words.boxName(box),
    beside: beside,
    error: (slip == null ? null : words.boxSlip(slip, draft)) ?? error,
    child: AppTextField(
      controller: field.text,
      focus: field.focus,
      spokenName: words.boxName(box),
      hint: hint,
      fill: AppColor.surface,
      keyboard: isNumber ? TextInputType.number : TextInputType.text,
      action: isNumber ? TextInputAction.next : TextInputAction.done,
      wrong: slip != null,
      commas: isNumber,
      formatters: isNumber
          ? const []
          : [CutAfter(_longestBroker, onCut: draft.cut)],
    ),
  );

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    BoxSlip? slip(MoveBox box) => draft.shownSlip(box, today);
    final amount = slip(MoveBox.amount);
    final day = slip(MoveBox.boughtOn);
    return GroupCard(
      words.portfolioPurchaseLabel,
      needed: true,
      children: [
        _typed(
          words,
          MoveBox.quantity,
          draft.quantity,
          slip(MoveBox.quantity),
          hint: words.moveQuantityHint,
          isNumber: true,
        ),
        MoveFrame(
          words.portfolioInvestedAmount,
          beside: words.moveMaximumBeside(rupees(draft.maximumMinor)),
          error: draft.isAbove
              ? words.moveMaximum(rupees(draft.maximumMinor))
              : amount == null
              ? null
              : words.boxSlip(amount, draft),
          isNotice: draft.isAbove || amount == BoxSlip.amountAboveMaximum,
          child: AmountBox(
            name: words.portfolioInvestedAmount,
            text: draft.amount.text,
            focus: draft.amount.focus,
            hidden: hidden,
            hint: words.moveAmountHint,
            isWrong: amount != null,
            formatters: [NotAbove(draft.maximumMinor, onAbove: draft.above)],
          ),
        ),
        MoveFrame(
          words.portfolioPurchaseDate,
          error: day == null ? null : words.boxSlip(day, draft),
          child: OpenField(
            switch (draft.boughtOn) {
              final day? => plainDay(day),
              null => words.portfolioDayHint,
            },
            name: words.portfolioPurchaseDate,
            focus: draft.day,
            isWrong: day != null,
            onTap: () => _chooseDay(context).ignore(),
          ),
        ),
        _typed(
          words,
          MoveBox.broker,
          draft.broker,
          slip(MoveBox.broker),
          hint: words.moveBrokerHint,
          beside: words.portfolioLength(
            draft.broker.text.text.runes.length,
            _longestBroker,
          ),
          error: draft.isCut ? words.goalNameCut(_longestBroker) : null,
        ),
        _Brokers(draft),
      ],
    );
  }
}

/// The broker of the Watchlist for an empty box, else the known names that
/// fit.
class _Brokers extends StatelessWidget {
  const _Brokers(this.draft);

  final MoveDraft draft;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final typed = draft.broker.text;
    final isEmpty = typed.text.trim().isEmpty;
    final names = isEmpty
        ? [?draft.bond.input.broker]
        : brokerSuggestions(typed.text);
    if (names.isEmpty) return const SizedBox.shrink();
    return Wrap(
      spacing: AppSpace.s,
      runSpacing: AppSpace.s,
      children: [
        for (final name in names)
          OutlinedButton(
            onPressed: () => typed.value = TextEditingValue(
              text: name,
              selection: TextSelection.collapsed(offset: name.length),
            ),
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.square(AppSize.touch),
              padding: const EdgeInsets.symmetric(horizontal: 11),
              tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              backgroundColor: AppColor.surface,
              foregroundColor: AppColor.slate,
              side: const BorderSide(color: AppColor.slate, width: 1.5),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(AppRadius.button),
              ),
            ),
            child: Text(
              isEmpty ? words.moveBrokerOffer(name) : name,
              style: AppText.help.copyWith(fontWeight: FontWeight.w600),
            ),
          ),
      ],
    );
  }
}
