import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/domain/usecases/quantity_slip.dart';
import 'package:app/features/watchlist/domain/usecases/value_per_unit.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/broker_field.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/group_title.dart';
import 'package:app/features/watchlist/presentation/widgets/note_field.dart';
import 'package:app/features/watchlist/presentation/widgets/owner_field.dart';
import 'package:app/features/watchlist/presentation/widgets/value_per_unit_row.dart';
import 'package:app/l10n/app_localizations.dart';

class TargetFields extends ConsumerWidget {
  const TargetFields(this.typed, {super.key});

  final TypedFields typed;

  String? _amountError(AppLocalizations words) {
    final TypedField(:text, :focus) = typed.targetInvested;
    if (moneyUnfinished(text.text) && focus.hasFocus) return null;
    return switch (moneySlip(text.text)) {
      MoneySlip.notNumber => words.amountNotNumber,
      MoneySlip.notAboveZero => words.amountNotAboveZero,
      MoneySlip.tooManyDecimals => words.amountTooManyDecimals,
      MoneySlip.tooLarge => words.amountTooLarge,
      null => null,
    };
  }

  String? _quantityError(AppLocalizations words) =>
      switch (quantitySlip(typed.plannedQuantity.text.text)) {
        QuantitySlip.notWhole => words.quantityNotWhole,
        QuantitySlip.outOfRange => words.quantityOutOfRange,
        null => null,
      };

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final words = AppLocalizations.of(context);
    final hidden = ref.watch(
      frameProvider.select((frame) => frame.amountsHidden),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        GroupTitle(words.groupTarget, needed: false),
        ListenableBuilder(
          listenable: Listenable.merge([
            typed.targetInvested.changes,
            typed.plannedQuantity.changes,
          ]),
          builder: (context, _) => Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: AppSpace.s,
            children: [
              _pair(words, hidden: hidden),
              ValuePerUnitRow(
                valuePerUnit(
                  typed.targetInvested.text.text,
                  typed.plannedQuantity.text.text,
                ),
                hidden: hidden,
              ),
            ],
          ),
        ),
        const SizedBox(height: AppSpace.s),
        BrokerField(typed.broker),
        const SizedBox(height: AppSpace.s),
        NoteField(typed.note),
      ],
    );
  }

  Widget _pair(AppLocalizations words, {required bool hidden}) {
    final TypedField(:text, :focus) = typed.targetInvested;
    final amountError = _amountError(words);
    final quantityError = _quantityError(words);
    return FactPair(
      OwnerField(
        typed.targetInvested,
        label: words.targetInvested,
        hint: words.targetInvestedHint,
        keyboard: const TextInputType.numberWithOptions(decimal: true),
        action: TextInputAction.next,
        wrong: amountError != null,
        commas: true,
        masked: hidden && !focus.hasFocus && text.text.isNotEmpty,
      ),
      OwnerField(
        typed.plannedQuantity,
        label: words.plannedQuantity,
        hint: words.plannedQuantityHint,
        keyboard: TextInputType.number,
        action: TextInputAction.next,
        wrong: quantityError != null,
        commas: true,
      ),
      firstNote: OwnerError(amountError),
      secondNote: OwnerError(quantityError),
    );
  }
}
