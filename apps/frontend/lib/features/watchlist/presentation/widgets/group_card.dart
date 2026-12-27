import 'package:flutter/material.dart';

import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/card_band.dart';
import 'package:app/l10n/app_localizations.dart';

/// One part of the form (A, B, C or D) in its own card.
class GroupCard extends StatelessWidget {
  const GroupCard(
    this.title, {
    required this.needed,
    required this.children,
    super.key,
  });

  final String title;

  /// All boxes of the group must be full; else they are optional.
  final bool needed;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return AppCard(
      band: CardBand(
        title,
        tag: needed ? words.allNeeded : words.optional,
        strong: needed,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: children,
      ),
    );
  }
}
