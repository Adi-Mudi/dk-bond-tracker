import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/presentation/widgets/goal_parts.dart';
import 'package:app/features/goals/presentation/widgets/goal_table.dart';
import 'package:app/l10n/app_localizations.dart';

class LinkedBonds extends StatelessWidget {
  const LinkedBonds(
    this.bonds, {
    required this.hidden,
    required this.onOpen,
    required this.onLink,
    super.key,
  });

  final List<LinkedBond> bonds;
  final bool hidden;
  final ValueChanged<String> onOpen;

  /// Opens the Portfolio, where a bond gets its goal.
  final VoidCallback onLink;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return AppCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          GoalHeading(words.goalBonds),
          const SizedBox(height: AppSpace.s),
          if (bonds.isEmpty) ...[
            Text(
              words.goalNoBonds,
              style: AppText.body.copyWith(fontWeight: FontWeight.w700),
            ),
            Text(
              words.goalNoBondsHelp,
              style: AppText.body.copyWith(color: AppColor.slate),
            ),
            GoalButton(words.goalLinkBond, white: true, onTap: onLink),
          ] else
            Column(
              spacing: AppSpace.s,
              children: [
                for (final bond in bonds)
                  _Bond(bond, hidden: hidden, onOpen: () => onOpen(bond.id)),
              ],
            ),
        ],
      ),
    );
  }
}

class _Bond extends ReadingWidget {
  const _Bond(this.bond, {required this.hidden, required this.onOpen});

  final LinkedBond bond;
  final bool hidden;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final facts = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _Line(CopyTag.company(bond.company, bond.isin, letters: AppText.pill)),
        Wrap(
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            _Line(CopyTag.isin(bond.isin)),
            if (bond.coupon case final coupon?)
              Text(
                words.percentValue(coupon.toStringAsFixed(2)),
                style: AppText.caption.copyWith(color: AppColor.slate),
              ),
          ],
        ),
      ],
    );
    final interest = MergeSemantics(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.end,
        children: [
          AmountText(
            bond.interest,
            hidden: hidden,
            style: AppText.pill.copyWith(
              color: AppColor.success,
              fontWeight: FontWeight.w700,
            ),
          ),
          Text(
            words.goalInterest,
            textAlign: TextAlign.end,
            style: AppText.caption.copyWith(color: AppColor.success),
          ),
        ],
      ),
    );
    const sign = Icon(Icons.chevron_right, size: 21, color: AppColor.slate);
    // An ISIN must not break.
    final stacked =
        largeLetters(context) || MediaQuery.sizeOf(context).width < 400;
    return Semantics(
      container: true,
      explicitChildNodes: true,
      button: true,
      label: words.goalOpenBond(bond.company),
      onTap: onOpen,
      child: Material(
        color: AppColor.canvas,
        shape: RoundedRectangleBorder(
          side: const BorderSide(color: AppColor.hairline),
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onOpen,
          excludeFromSemantics: true,
          // Each copy sign keeps its whole touch area inside the card.
          child: OverhangHost(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 5, 11, 5),
              child: stacked
                  ? Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        facts,
                        Padding(
                          padding: const EdgeInsets.only(bottom: 9),
                          child: Row(
                            mainAxisAlignment: MainAxisAlignment.end,
                            spacing: AppSpace.s,
                            children: [
                              Flexible(child: interest),
                              sign,
                            ],
                          ),
                        ),
                      ],
                    )
                  : Row(
                      spacing: AppSpace.s,
                      children: [
                        Expanded(child: facts),
                        SizedBox(width: 72, child: interest),
                        sign,
                      ],
                    ),
            ),
          ),
        ),
      ),
    );
  }
}

/// A line as high as the touch area of its copy sign.
class _Line extends StatelessWidget {
  const _Line(this.tag);

  final CopyTag tag;

  @override
  Widget build(BuildContext context) => ConstrainedBox(
    constraints: const BoxConstraints(minHeight: AppSize.touch),
    child: Align(
      alignment: Alignment.centerLeft,
      widthFactor: 1,
      heightFactor: 1,
      child: tag,
    ),
  );
}
