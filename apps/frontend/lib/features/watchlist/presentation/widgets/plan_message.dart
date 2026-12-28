import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_box.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/l10n/app_localizations.dart';

/// Planned Quantity beside the bonds of an average day with trades.
class PlanMessage extends StatelessWidget {
  const PlanMessage(this.known, {required this.quantity, super.key});

  final Liquidity known;
  final int? quantity;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final plan = quantity;
    final perDay = known.bondsPerDay;
    if (plan == null || perDay == null || known.grade == null) {
      return const SizedBox.shrink();
    }
    final large = plan > perDay;
    final say = large ? words.planLarge : words.planSmall;
    return MessageBox.rows(
      tone: large ? MessageTone.caution : MessageTone.good,
      title: large ? words.planLargeTitle : words.planSmallTitle,
      rows: [
        say(
          words.someBonds(plan),
          known.daysTraded,
          known.daysKnown,
          words.someBonds(perDay),
        ),
      ],
    );
  }
}

/// The same message under Planned Quantity in Details (FE-D-50).
class SavedPlanMessage extends ConsumerWidget {
  const SavedPlanMessage(this.facts, {required this.quantity, super.key});

  final BondFacts facts;
  final int? quantity;

  @override
  Widget build(BuildContext context, WidgetRef ref) =>
      PlanMessage(knownLiquidity(ref, facts), quantity: quantity);
}
