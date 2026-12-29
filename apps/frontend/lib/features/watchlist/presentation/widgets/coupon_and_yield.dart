import 'package:flutter/material.dart';

import 'package:app/features/watchlist/domain/usecases/percent_slip.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/owner_field.dart';
import 'package:app/l10n/app_localizations.dart';

class CouponAndYield extends StatelessWidget {
  const CouponAndYield({
    required this.coupon,
    required this.expectedYield,
    this.couponNote,
    this.needed = false,
    super.key,
  });

  final Widget coupon;
  final Widget? couponNote;
  final TypedField expectedYield;

  /// Save found Expected Yield empty.
  final bool needed;

  String? _error(AppLocalizations words) {
    final typed = expectedYield.text.text;
    if (percentUnfinished(typed) && expectedYield.focus.hasFocus) return null;
    return switch (percentSlip(typed)) {
      PercentSlip.notNumber => words.percentNotNumber,
      PercentSlip.outOfRange => words.percentOutOfRange,
      PercentSlip.tooManyDecimals => words.percentTooManyDecimals,
      null => null,
    };
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: expectedYield.changes,
    builder: (context, _) {
      final words = AppLocalizations.of(context);
      final error = _error(words);
      return FactPair(
        coupon,
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            OwnerField(
              expectedYield,
              label: words.expectedYield,
              hint: words.expectedYieldHint,
              keyboard: const TextInputType.numberWithOptions(decimal: true),
              wrong: error != null || needed,
            ),
            if (needed) const NeededNote(),
          ],
        ),
        firstNote: couponNote,
        secondNote: OwnerError(error),
      );
    },
  );
}
