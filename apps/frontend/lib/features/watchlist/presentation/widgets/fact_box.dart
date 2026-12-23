import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

class FactBox extends StatelessWidget {
  const FactBox({
    required this.label,
    required this.fetched,
    this.value,
    this.spoken,
    super.key,
  });

  final String label;
  final bool fetched;
  final String? value;
  final String? spoken;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        FactLabel(label, auto: value != null),
        const SizedBox(height: AppSpace.xs),
        Container(
          constraints: const BoxConstraints(minHeight: 36),
          alignment: AlignmentDirectional.centerStart,
          padding: const EdgeInsets.all(AppSpace.s),
          decoration: BoxDecoration(
            color: AppColor.canvas,
            border: Border.all(color: AppColor.hairline),
            borderRadius: BorderRadius.circular(AppRadius.button),
          ),
          child: FactValue(value: value, spoken: spoken, fetched: fetched),
        ),
      ],
    ),
  );
}

class FactValue extends StatelessWidget {
  const FactValue({required this.fetched, this.value, this.spoken, super.key});

  final bool fetched;
  final String? value;
  final String? spoken;

  @override
  Widget build(BuildContext context) => !fetched
      ? const SizedBox.shrink()
      : Text(
          value ?? '—',
          semanticsLabel: value == null
              ? AppLocalizations.of(context).factMissing
              : spoken,
          style: AppText.help,
        );
}

class FactLabel extends StatelessWidget {
  const FactLabel(this.text, {required this.auto, super.key});

  final String text;
  final bool auto;

  @override
  Widget build(BuildContext context) => ConstrainedBox(
    constraints: const BoxConstraints(minHeight: AppSize.icon),
    child: Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: AppSpace.xs,
      children: [
        Text(text, style: AppText.micro.copyWith(color: AppColor.slate)),
        if (auto)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.xs),
            decoration: BoxDecoration(
              color: AppColor.canvas,
              border: Border.all(color: AppColor.hairline),
              borderRadius: BorderRadius.circular(AppSpace.xs),
            ),
            child: Text(
              AppLocalizations.of(context).autoChip,
              style: AppText.navCode.copyWith(color: AppColor.accent),
            ),
          ),
      ],
    ),
  );
}

bool largeLetters(BuildContext context) =>
    MediaQuery.textScalerOf(context).scale(1) > 1.3;

class FactPair extends StatelessWidget {
  const FactPair(this.first, this.second, {super.key});

  final Widget first;
  final Widget second;

  @override
  Widget build(BuildContext context) {
    if (largeLetters(context)) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          first,
          const SizedBox(height: AppSpace.s),
          second,
        ],
      );
    }
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(child: first),
        const SizedBox(width: AppSpace.s),
        Expanded(child: second),
      ],
    );
  }
}
