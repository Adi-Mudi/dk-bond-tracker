import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/domain/usecases/risk_wait.dart';
import 'package:app/features/watchlist/presentation/state/save_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';
import 'package:app/l10n/app_localizations.dart';

extension RiskWaitWords on AppLocalizations {
  String riskTitle(RiskyRating risky) => switch (risky.grade) {
    _ when risky.noEndDate => highRiskBond(noEndDate),
    final grade? =>
      risky.group == WaitGroup.riskier
          ? riskierBond(grade)
          : highRiskBond(grade),
    _ when risky.unrated => highRiskBond(unrated),
    _ => highRiskUnknown,
  };

  String _riskFact(RiskyRating risky) => switch (risky.grade) {
    final grade? => switch (risky.agency) {
      final agency? => ratingBy(grade, agencyName(agency)),
      null => '$factRating $grade',
    },
    null => risky.unrated ? noAgencyRated : ratingNotKnown,
  };

  String _riskWhy(RiskyRating risky) =>
      waitOfRating(risky.grade) == WaitGroup.riskier
      ? riskierWhy(risky.grade ?? '')
      : risky.grade != null
      ? lowRatingNote
      : risky.unrated
      ? treatAsHigh
      : noWebsiteTold;
}

MessageTone riskTone(RiskyRating risky) =>
    risky.group == WaitGroup.riskier ? MessageTone.caution : MessageTone.danger;

/// Shows the wait; true when the owner confirmed the risk.
Future<bool> showRiskWindow(BuildContext context) async =>
    await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (context) => const _RiskWindow(),
    ) ??
    false;

class _RiskWindow extends ConsumerWidget {
  const _RiskWindow();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // The app was left: the window goes, nothing is saved.
    ref.listen(saveProvider.select((view) => view.wait == null), (_, gone) {
      final open = ModalRoute.of(context)?.isCurrent ?? false;
      if (gone && open) Navigator.pop(context, false);
    });
    final wait = ref.watch(saveProvider.select((view) => view.wait));
    if (wait == null) return const SizedBox.shrink();
    final words = AppLocalizations.of(context);
    final tone = riskTone(wait.rating);
    final title = words.riskTitle(wait.rating);
    // A bond without an end date waits with a good rating too.
    final ratingAsks =
        !wait.rating.noEndDate || waitOfRating(wait.rating.grade) != null;
    return Dialog(
      backgroundColor: AppColor.surface,
      insetPadding: const EdgeInsets.all(AppSpace.m),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppRadius.sheet),
      ),
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(AppSpace.m),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          spacing: AppSpace.m,
          children: [
            Semantics(
              header: true,
              label: spoken(title),
              excludeSemantics: true,
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                spacing: AppSpace.s,
                children: [
                  Icon(tone.sign, color: tone.color),
                  Expanded(
                    child: Text(
                      title,
                      style: AppText.heading.copyWith(color: tone.color),
                    ),
                  ),
                ],
              ),
            ),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (wait.company case final name?)
                  CompanyName(name, style: AppText.messageStrong),
                IsinTag(wait.isin),
                if (ratingAsks) _Spoken(words._riskFact(wait.rating)),
              ],
            ),
            if (wait.rating.noEndDate) _Spoken(words.noEndDateNote),
            if (ratingAsks) _Spoken(words._riskWhy(wait.rating)),
            if (!wait.over) Center(child: WaitRing(wait, size: 72)),
            _Confirm(wait),
            TextButton(
              style: TextButton.styleFrom(
                foregroundColor: AppColor.accent,
                minimumSize: const Size.square(AppSize.touch),
              ),
              onPressed: () => Navigator.pop(context, false),
              child: Text(words.goBack, style: AppText.button),
            ),
          ],
        ),
      ),
    );
  }
}

class _Spoken extends StatelessWidget {
  const _Spoken(this.text);

  final String text;

  @override
  Widget build(BuildContext context) =>
      Text(text, semanticsLabel: spoken(text), style: AppText.message);
}

class _Confirm extends StatelessWidget {
  const _Confirm(this.wait);

  final RiskWait wait;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return FilledButton(
      style: waitingStyle,
      onPressed: wait.over ? () => Navigator.pop(context, true) : null,
      child: Text(
        wait.over ? words.understand : words.saveAnywayIn(wait.left),
        textAlign: TextAlign.center,
      ),
    );
  }
}

/// Grey with a text that can still be read.
final ButtonStyle waitingStyle = FilledButton.styleFrom(
  disabledBackgroundColor: AppColor.hairline,
  disabledForegroundColor: AppColor.ink,
);

class WaitRing extends StatelessWidget {
  const WaitRing(this.wait, {required this.size, super.key});

  final RiskWait wait;
  final double size;

  @override
  Widget build(BuildContext context) => ExcludeSemantics(
    child: SizedBox.square(
      dimension: size,
      child: Stack(
        fit: StackFit.expand,
        children: [
          if (!MediaQuery.disableAnimationsOf(context))
            CircularProgressIndicator(
              value: wait.left / wait.rating.group.seconds,
              strokeWidth: size / 14,
              color: riskTone(wait.rating).color,
              backgroundColor: AppColor.surface,
            ),
          Padding(
            padding: EdgeInsets.all(size / 5),
            child: FittedBox(
              child: Text(
                '${wait.left}',
                style: AppText.button.copyWith(
                  color: riskTone(wait.rating).color,
                  fontWeight: FontWeight.w700,
                  fontFeatures: const [FontFeature.tabularFigures()],
                ),
              ),
            ),
          ),
        ],
      ),
    ),
  );
}
