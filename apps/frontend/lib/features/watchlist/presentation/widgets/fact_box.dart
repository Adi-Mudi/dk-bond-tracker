import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/copy_text.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/l10n/app_localizations.dart';

class FactBox extends StatelessWidget {
  const FactBox({
    required this.label,
    required this.fetched,
    this.value,
    this.mark,
    this.alarm = false,
    this.tag,
    this.fill = false,
    this.own = false,
    this.hidden = false,
    this.hint,
    this.needed = false,
    this.look,
    this.onEdit,
    super.key,
  });

  final String label;
  final bool fetched;
  final String? value;
  final BoxMark? mark;

  /// Red without a sign: a message near the box says why.
  final bool alarm;
  final Widget? tag;

  /// As tall as its neighbour in a [FactPair].
  final bool fill;

  /// The value is one of the owner: white with a green line.
  final bool own;

  /// Dots stand for an amount.
  final bool hidden;

  /// What to do, in a box that is still empty.
  final String? hint;

  /// How the value looks where no sign or colour of a message counts.
  final TextStyle? look;

  /// Save found the box empty.
  final bool needed;

  /// Shows the pencil.
  final VoidCallback? onEdit;

  /// A danger is never covered by a softer colour.
  BoxMark? get _mark => alarm && mark == BoxMark.notice ? null : mark;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final mark = _mark;
    final shown = FactValue(
      value: value,
      fetched: fetched,
      mark: mark,
      alarm: alarm,
      hidden: hidden,
      hint: hint,
      look: look,
    );
    final content = tag == null
        ? shown
        : SizedBox(
            width: double.infinity,
            child: Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: AppSpace.s,
              runSpacing: AppSpace.xs,
              children: [shown, ?tag],
            ),
          );
    // The line is drawn inside, so that the pencil has its full 48 dp.
    final box = DecoratedBox(
      decoration: BoxDecoration(
        color: needed
            ? AppColor.surface
            : mark?.background ?? (own ? AppColor.surface : AppColor.canvas),
        border: Border.all(
          width: needed ? 2 : 1,
          color: needed
              ? AppColor.error
              : mark?.color ??
                    (alarm
                        ? AppColor.error
                        : own
                        ? AppColor.accent
                        : AppColor.hairline),
        ),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      child: Container(
        constraints: BoxConstraints(
          minHeight: onEdit == null ? 36 : AppSize.touch,
        ),
        alignment: AlignmentDirectional.centerStart,
        padding: onEdit == null
            ? const EdgeInsets.all(AppSpace.s + 1)
            : const EdgeInsetsDirectional.only(start: AppSpace.s + 1),
        child: onEdit == null
            ? content
            : Row(
                children: [
                  Expanded(child: content),
                  IconButton(
                    onPressed: onEdit,
                    tooltip: words.editFact(label),
                    constraints: const BoxConstraints.tightFor(
                      width: AppSize.touch,
                      height: AppSize.touch,
                    ),
                    iconSize: AppSize.icon,
                    color: AppColor.accent,
                    icon: const Icon(Icons.edit_outlined),
                  ),
                ],
              ),
      ),
    );
    final labelled = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        FactLabel(label),
        const SizedBox(height: AppSpace.xs),
        if (fill && !largeLetters(context)) Expanded(child: box) else box,
        if (own)
          Semantics(label: words.yourValue, child: const SizedBox.shrink()),
        if (needed) const NeededNote(),
      ],
    );
    return fetched ? MergeSemantics(child: labelled) : labelled;
  }
}

/// Under an empty box that Save needs.
class NeededNote extends StatelessWidget {
  const NeededNote({super.key});

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.xxs),
    child: Row(
      spacing: AppSpace.xs,
      children: [
        const Icon(
          Icons.warning_amber_rounded,
          size: AppSize.iconSmall,
          color: AppColor.error,
        ),
        Flexible(
          child: Text(
            AppLocalizations.of(context).needed,
            style: AppText.caption.copyWith(
              color: AppColor.error,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ],
    ),
  );
}

class FactValue extends StatelessWidget {
  const FactValue({
    required this.fetched,
    this.value,
    this.mark,
    this.alarm = false,
    this.hidden = false,
    this.hint,
    this.look,
    super.key,
  });

  final String? hint;
  final TextStyle? look;
  final bool fetched;
  final String? value;
  final BoxMark? mark;
  final bool alarm;
  final bool hidden;

  @override
  Widget build(BuildContext context) => !fetched
      ? const SizedBox.shrink()
      : value == null
      ? Text(
          hint ?? '—',
          semanticsLabel: AppLocalizations.of(context).factMissing,
          style: hint == null
              ? AppText.help
              : AppText.help.copyWith(color: AppColor.slate),
        )
      : hidden
      ? Text(
          AppLocalizations.of(context).amountDots,
          semanticsLabel: AppLocalizations.of(context).amountHidden,
          style: AppText.help,
        )
      : mark == null
      ? CopyText(
          value!,
          style: alarm
              ? AppText.button.copyWith(color: AppColor.error)
              : AppText.help.merge(look),
        )
      : !mark!.hasSign
      ? CopyText(
          value!,
          style: AppText.button.copyWith(
            color: mark!.color,
            fontWeight: FontWeight.w600,
          ),
        )
      : Row(
          mainAxisSize: MainAxisSize.min,
          spacing: AppSpace.xs,
          children: [
            RiskIcon(mark!.color),
            Flexible(
              child: CopyText(
                value!,
                style: AppText.button.copyWith(color: mark!.color),
              ),
            ),
          ],
        );
}

class FactLabel extends StatelessWidget {
  const FactLabel(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => ConstrainedBox(
    constraints: const BoxConstraints(minHeight: AppSize.icon),
    child: Align(
      alignment: AlignmentDirectional.topStart,
      widthFactor: 1,
      heightFactor: 1,
      child: Text(text, style: AppText.micro.copyWith(color: AppColor.slate)),
    ),
  );
}

class FactPair extends StatelessWidget {
  const FactPair(
    this.first,
    this.second, {
    this.firstNote,
    this.secondNote,
    this.firstChange,
    this.secondChange,
    super.key,
  });

  final Widget first;
  final Widget second;
  final Widget? firstNote;
  final Widget? secondNote;

  /// Short lines that stand under their own box.
  final Widget? firstChange;
  final Widget? secondChange;

  @override
  Widget build(BuildContext context) {
    if (largeLetters(context)) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          first,
          ?firstChange,
          ?firstNote,
          const SizedBox(height: AppSpace.s),
          second,
          ?secondChange,
          ?secondNote,
        ],
      );
    }
    final pair = IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(child: first),
          const SizedBox(width: AppSpace.s),
          Expanded(child: second),
        ],
      ),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        pair,
        if (firstChange != null || secondChange != null)
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            spacing: AppSpace.s,
            children: [
              for (final change in [firstChange, secondChange])
                Expanded(child: change ?? const SizedBox.shrink()),
            ],
          ),
        ?firstNote,
        ?secondNote,
      ],
    );
  }
}
