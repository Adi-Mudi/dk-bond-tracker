import 'package:flutter/material.dart';

import 'package:app/features/watchlist/domain/usecases/percent_slip.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/owner_field.dart';
import 'package:app/l10n/app_localizations.dart';

/// The one needed value that no website gives: it stands under Fetch
/// (FE-D-45).
class ExpectedYield extends StatelessWidget {
  const ExpectedYield(this.typed, {this.needed = false, super.key});

  final TypedField typed;

  /// Save found it empty.
  final bool needed;

  String? _error(AppLocalizations words) {
    final text = typed.text.text;
    if (percentUnfinished(text) && typed.focus.hasFocus) return null;
    return switch (percentSlip(text)) {
      PercentSlip.notNumber => words.percentNotNumber,
      PercentSlip.outOfRange => words.percentOutOfRange,
      PercentSlip.tooManyDecimals => words.percentTooManyDecimals,
      null => null,
    };
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: typed.changes,
    builder: (context, _) {
      final words = AppLocalizations.of(context);
      final error = _error(words);
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OwnerField(
            typed,
            label: words.expectedYield,
            hint: words.expectedYieldHint,
            keyboard: const TextInputType.numberWithOptions(decimal: true),
            wrong: error != null || needed,
          ),
          if (needed) const NeededNote(),
          OwnerError(error),
        ],
      );
    },
  );
}
