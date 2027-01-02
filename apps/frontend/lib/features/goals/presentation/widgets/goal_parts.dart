import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/l10n/app_localizations.dart';

/// Nov 2026
String monthOf(GoalMonth month) =>
    monthWords(DateTime(month.year, month.month));

/// Nov 2026 to Dec 2027
String monthsOf(AppLocalizations words, GoalMonth from, GoalMonth to) =>
    words.goalMonths(monthOf(from), monthOf(to));

/// ₹ 1,02,880, or dots while the amounts are hidden.
String amountOf(AppLocalizations words, int paise, {required bool hidden}) =>
    hidden ? '₹\u00a0${words.amountDots}' : rupees(paise);

/// An amount; dots are read aloud as "hidden".
class AmountText extends StatelessWidget {
  const AmountText(
    this.paise, {
    required this.hidden,
    required this.style,
    this.around,
    super.key,
  });

  final int paise;
  final bool hidden;
  final TextStyle style;

  /// A sentence with the amount in it.
  final String Function(String amount)? around;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    String said(String amount) => around?.call(amount) ?? amount;
    return Text(
      said(amountOf(words, paise, hidden: hidden)),
      semanticsLabel: hidden ? said(words.amountHidden) : null,
      style: style.copyWith(fontFeatures: evenDigits),
    );
  }
}

/// All digits have the same width, so amounts stand below each other.
const evenDigits = [FontFeature.tabularFigures()];

/// The grey line around things that are not a card.
final Color greyLine = AppColor.slate.withValues(alpha: 0.75);

enum PillTone {
  good(AppColor.success, AppColor.successSoft),
  bad(AppColor.error, AppColor.errorSoft),
  soon(AppColor.warning, AppColor.warningSoft),
  quiet(AppColor.slate, AppColor.canvas);

  const PillTone(this.color, this.background);

  final Color color;
  final Color background;
}

class GoalPill extends StatelessWidget {
  const GoalPill(this.text, this.tone, {this.dim = false, super.key});

  /// The state of a goal in its colour.
  GoalPill.state(
    AppLocalizations words,
    GoalState state, {
    this.dim = false,
    super.key,
  }) : text = switch (state) {
         GoalState.behind => words.goalBehind,
         GoalState.dueSoon => words.goalDueSoon,
         GoalState.onTrack => words.goalOnTrack,
         GoalState.completed => words.goalCompleted,
         GoalState.archived => words.goalArchivedState,
       },
       tone = switch (state) {
         GoalState.behind => PillTone.bad,
         GoalState.dueSoon => PillTone.soon,
         GoalState.onTrack => PillTone.good,
         GoalState.completed || GoalState.archived => PillTone.quiet,
       };

  final String text;
  final PillTone tone;

  /// On a grey card.
  final bool dim;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 2),
    decoration: ShapeDecoration(
      color: dim ? AppColor.cardBand : tone.background,
      shape: StadiumBorder(side: BorderSide(color: tone.color)),
    ),
    child: Text(
      text,
      style: AppText.caption.copyWith(
        color: tone.color,
        fontWeight: FontWeight.w500,
      ),
    ),
  );
}

/// The bar of a goal: how much of the target is saved.
class GoalRail extends StatelessWidget {
  const GoalRail(this.progress, {this.color = AppColor.accent, super.key});

  final double progress;
  final Color color;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 10),
    child: Semantics(
      label: AppLocalizations.of(context).goalProgress,
      value: '${(progress * 100).round()}%',
      child: ClipRRect(
        borderRadius: BorderRadius.circular(5),
        child: Container(
          height: 7,
          color: AppColor.cardBand,
          alignment: AlignmentDirectional.centerStart,
          child: FractionallySizedBox(
            widthFactor: progress,
            heightFactor: 1,
            child: ColoredBox(color: color),
          ),
        ),
      ),
    ),
  );
}

/// A red or a yellow box: a bold line, and what belongs to it.
class GoalMessage extends StatelessWidget {
  const GoalMessage(
    this.title, {
    this.sign = true,
    this.warning = false,
    this.children = const [],
    super.key,
  });

  final String title;
  final bool sign;

  /// Yellow in place of red.
  final bool warning;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final color = warning ? AppColor.warning : AppColor.error;
    return Container(
      margin: const EdgeInsets.only(bottom: 9),
      padding: warning
          ? const EdgeInsets.symmetric(horizontal: 12, vertical: 10)
          : const EdgeInsets.symmetric(horizontal: 11, vertical: 9),
      decoration: BoxDecoration(
        color: warning ? AppColor.warningSoft : AppColor.errorSoft,
        border: warning
            ? Border.all(color: color.withValues(alpha: 0.4))
            : Border.all(color: color, width: 2),
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
      child: DefaultTextStyle.merge(
        style: AppText.help.copyWith(color: color),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Semantics(
              liveRegion: true,
              child: Text.rich(
                TextSpan(
                  children: [
                    if (sign)
                      WidgetSpan(
                        alignment: PlaceholderAlignment.middle,
                        child: Padding(
                          padding: const EdgeInsetsDirectional.only(end: 2),
                          child: Icon(
                            Icons.warning_rounded,
                            size: 15,
                            color: color,
                          ),
                        ),
                      ),
                    TextSpan(text: title),
                  ],
                ),
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
            ),
            ...children,
          ],
        ),
      ),
    );
  }
}

/// Something did not work: Try again, and Dismiss when something is behind it.
class GoalProblem extends StatelessWidget {
  const GoalProblem({
    required this.title,
    required this.text,
    required this.onAgain,
    this.onDismiss,
    super.key,
  });

  final String title;
  final String text;
  final VoidCallback onAgain;
  final VoidCallback? onDismiss;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return GoalMessage(
      title,
      children: [
        Text(text),
        Padding(
          padding: const EdgeInsets.only(top: AppSpace.s),
          child: Wrap(
            spacing: AppSpace.s,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              FilledButton(
                style: FilledButton.styleFrom(
                  backgroundColor: AppColor.error,
                  padding: const EdgeInsets.symmetric(horizontal: 14),
                  textStyle: AppText.help.copyWith(fontWeight: FontWeight.w600),
                ),
                onPressed: onAgain,
                child: Text(words.tryAgain),
              ),
              if (onDismiss != null)
                SizedBox(
                  width: 90 * MediaQuery.textScalerOf(context).scale(1),
                  child: GoalLink(words.dismiss, onTap: onDismiss!),
                ),
            ],
          ),
        ),
      ],
    );
  }
}

final TextStyle _strong = AppText.body.copyWith(fontWeight: FontWeight.w600);

/// The button over the full width of a page.
class GoalButton extends StatelessWidget {
  const GoalButton(
    this.text, {
    required this.onTap,
    this.white = false,
    this.above = AppSpace.s,
    super.key,
  });

  final String text;
  final VoidCallback? onTap;
  final bool white;

  /// The room over the button.
  final double above;

  @override
  Widget build(BuildContext context) => Padding(
    padding: EdgeInsets.only(top: above),
    child: SizedBox(
      width: double.infinity,
      child: FilledButton(
        style: FilledButton.styleFrom(
          backgroundColor: white ? AppColor.surface : null,
          foregroundColor: white ? AppColor.accent : null,
          side: white ? const BorderSide(color: AppColor.accent) : null,
          disabledBackgroundColor: AppColor.hairline,
          disabledForegroundColor: AppColor.ink,
          padding: const EdgeInsets.symmetric(horizontal: 14),
          textStyle: _strong,
        ),
        onPressed: onTap,
        child: Text(text, textAlign: TextAlign.center),
      ),
    ),
  );
}

/// A button without a line, for example Cancel.
class GoalLink extends StatelessWidget {
  const GoalLink(this.text, {required this.onTap, super.key});

  final String text;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => TextButton(
    style: TextButton.styleFrom(
      foregroundColor: AppColor.accent,
      disabledForegroundColor: AppColor.slate,
      minimumSize: const Size.square(AppSize.touch),
      textStyle: AppText.button,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
    ),
    onPressed: onTap,
    child: Text(text),
  );
}
