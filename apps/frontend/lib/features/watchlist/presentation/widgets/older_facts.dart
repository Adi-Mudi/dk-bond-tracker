import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/l10n/app_localizations.dart';

/// Names the boxes whose fact comes from an earlier Fetch.
class OlderFacts extends StatelessWidget {
  const OlderFacts(this.facts, {super.key});

  final BondFacts facts;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final names = facts.older.map(words.factName).nonNulls;
    if (names.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.s),
      child: Text(
        words.olderFacts(names.join(', ')),
        style: AppText.caption.copyWith(color: AppColor.slate),
      ),
    );
  }
}
