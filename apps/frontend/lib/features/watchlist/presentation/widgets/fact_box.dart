import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/copy_text.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/l10n/app_localizations.dart';

class FactBox extends StatelessWidget {
  const FactBox({
    required this.label,
    required this.fetched,
    this.value,
    this.risk,
    this.fill = false,
    super.key,
  });

  final String label;
  final bool fetched;
  final String? value;
  final RiskSign? risk;

  /// As tall as its neighbour in a [FactPair].
  final bool fill;

  @override
  Widget build(BuildContext context) {
    final box = Container(
      constraints: const BoxConstraints(minHeight: 36),
      alignment: AlignmentDirectional.centerStart,
      padding: const EdgeInsets.all(AppSpace.s),
      decoration: BoxDecoration(
        color: risk?.background ?? AppColor.canvas,
        border: Border.all(color: risk?.color ?? AppColor.hairline),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      child: FactValue(value: value, fetched: fetched, risk: risk),
    );
    return MergeSemantics(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          FactLabel(label),
          const SizedBox(height: AppSpace.xs),
          if (fill && !largeLetters(context)) Expanded(child: box) else box,
        ],
      ),
    );
  }
}

class FactValue extends StatelessWidget {
  const FactValue({required this.fetched, this.value, this.risk, super.key});

  final bool fetched;
  final String? value;
  final RiskSign? risk;

  @override
  Widget build(BuildContext context) => !fetched
      ? const SizedBox.shrink()
      : value == null
      ? Text(
          '—',
          semanticsLabel: AppLocalizations.of(context).factMissing,
          style: AppText.help,
        )
      : risk == null
      ? CopyText(value!, style: AppText.help)
      : Row(
          spacing: AppSpace.xs,
          children: [
            RiskIcon(risk!),
            Flexible(
              child: CopyText(
                value!,
                style: AppText.button.copyWith(color: risk!.color),
              ),
            ),
          ],
        );
}

class FactLabel extends StatelessWidget {
  const FactLabel(this.text, {this.risk, super.key});

  final String text;
  final RiskSign? risk;

  @override
  Widget build(BuildContext context) => ConstrainedBox(
    constraints: const BoxConstraints(minHeight: AppSize.icon),
    child: Text(
      text,
      style: risk == null
          ? AppText.micro.copyWith(color: AppColor.slate)
          : AppText.button.copyWith(color: risk!.color),
    ),
  );
}

bool largeLetters(BuildContext context) =>
    MediaQuery.textScalerOf(context).scale(1) > 1.3;

class FactPair extends StatelessWidget {
  const FactPair(
    this.first,
    this.second, {
    this.firstNote,
    this.secondNote,
    super.key,
  });

  final Widget first;
  final Widget second;
  final Widget? firstNote;
  final Widget? secondNote;

  @override
  Widget build(BuildContext context) {
    if (largeLetters(context)) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          first,
          ?firstNote,
          const SizedBox(height: AppSpace.s),
          second,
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
      children: [pair, ?firstNote, ?secondNote],
    );
  }
}
