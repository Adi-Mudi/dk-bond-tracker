import 'package:flutter/material.dart';

import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/card_band.dart';
import 'package:app/l10n/app_localizations.dart';

/// One part of the form (A, B, C or D) in its own card.
class GroupCard extends StatelessWidget {
  const GroupCard(this.title, {required this.children, this.needed, super.key});

  final String title;

  /// All boxes of the group must be full; else they are optional. Null when
  /// the group is only for reading.
  final bool? needed;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return AppCard(
      band: CardBand(
        title,
        tag: switch (needed) {
          true => words.allNeeded,
          false => words.optional,
          null => null,
        },
        strong: needed ?? false,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: children,
      ),
    );
  }
}
