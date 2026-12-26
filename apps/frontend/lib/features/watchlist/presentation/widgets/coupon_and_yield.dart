import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/domain/usecases/percent_slip.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/isin_company.dart';
import 'package:app/l10n/app_localizations.dart';

class CouponAndYield extends StatelessWidget {
  const CouponAndYield({
    required this.coupon,
    required this.expectedYield,
    super.key,
  });

  final Widget coupon;
  final TypedField expectedYield;

  String? _error(AppLocalizations words) {
    final typed = expectedYield.text.text;
    if (typed.trim() == '.' && expectedYield.focus.hasFocus) return null;
    return switch (percentSlip(typed)) {
      PercentSlip.notNumber => words.percentNotNumber,
      PercentSlip.outOfRange => words.percentOutOfRange,
      PercentSlip.tooManyDecimals => words.percentTooManyDecimals,
      null => null,
    };
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([expectedYield.text, expectedYield.focus]),
    builder: (context, _) {
      final words = AppLocalizations.of(context);
      final error = _error(words);
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          FactPair(
            coupon,
            Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                ExcludeSemantics(child: FactLabel(words.expectedYield)),
                const SizedBox(height: AppSpace.xs),
                AppTextField(
                  controller: expectedYield.text,
                  focus: expectedYield.focus,
                  spokenName: words.expectedYield,
                  hint: words.expectedYieldHint,
                  fill: AppColor.surface,
                  keyboard: const TextInputType.numberWithOptions(
                    decimal: true,
                  ),
                  action: TextInputAction.done,
                  wrong: error != null,
                ),
              ],
            ),
          ),
          if (error != null)
            IsinNote(error, icon: Icons.error_outline, color: AppColor.error),
        ],
      );
    },
  );
}
