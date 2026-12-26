import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/data/repositories/bond_companies_repository.dart';
import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/entities/company_bonds.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/domain/usecases/isin_fixes.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/state/live_isin.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/company_bond_list.dart';
import 'package:app/features/watchlist/presentation/widgets/isin_company.dart';
import 'package:app/features/watchlist/presentation/widgets/isin_counter.dart';
import 'package:app/features/watchlist/presentation/widgets/isin_hints.dart';
import 'package:app/features/watchlist/presentation/widgets/lookup_status.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/features/watchlist/presentation/widgets/target_fields.dart';
import 'package:app/l10n/app_localizations.dart';

class AddBondForm extends ConsumerWidget {
  const AddBondForm({
    required this.isin,
    required this.isinFocus,
    required this.typed,
    super.key,
  });

  final TextEditingController isin;
  final FocusNode isinFocus;
  final TypedFields typed;

  void _fetch(WidgetRef ref) {
    if (!ref.read(isinLookupProvider).canFetch) return;
    final wanted = cleanIsin(isin.text);
    if (hasIsinForm(wanted)) {
      isin.text = wanted;
      typed.fetching(wanted);
      FocusManager.instance.primaryFocus?.unfocus();
    } else {
      isinFocus.requestFocus();
    }
    ref.read(isinLookupProvider.notifier).fetch(wanted).ignore();
  }

  void _use(WidgetRef ref, String chosen) {
    if (chosen != cleanIsin(isin.text)) {
      isin.text = chosen;
      ref.read(isinLookupProvider.notifier).edited();
    }
    _fetch(ref);
  }

  String? _error(AppLocalizations words, LiveIsin live, LookupStage stage) =>
      switch (live.slip) {
        (:final rule, :final place, from: _, to: _) => switch (rule) {
          IsinRule.country => words.slipCountry(place, place == 1 ? 'I' : 'N'),
          IsinRule.issuerType => words.slipIssuerType,
          IsinRule.company => words.slipCompany,
          IsinRule.sign => words.slipSign(place),
          IsinRule.lastDigit => words.slipLastDigit,
          IsinRule.length => words.slipLength,
        },
        null
            when live.mistyped &&
                stage != LookupStage.found &&
                stage != LookupStage.notFound =>
          words.isinMistyped,
        null when stage == LookupStage.invalid => words.isinInvalid,
        null => null,
      };

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final companies =
        ref.watch(bondCompaniesProvider).value ?? BondCompanies.none;
    final bonds = ref.watch(companyBondsProvider).value ?? CompanyBonds.none;
    return ListenableBuilder(
      listenable: isin,
      builder: (context, _) =>
          _form(context, ref, companies, LiveIsin(isin.text, companies, bonds)),
    );
  }

  Widget _form(
    BuildContext context,
    WidgetRef ref,
    BondCompanies companies,
    LiveIsin live,
  ) {
    final words = AppLocalizations.of(context);
    final view = ref.watch(isinLookupProvider);
    final error = _error(words, live, view.stage);
    final known = view.stage == LookupStage.found;
    final hints = known
        ? const <IsinFix>[]
        : live.hints.isEmpty
        ? view.hints
        : live.hints;
    return Container(
      padding: const EdgeInsets.all(AppSpace.m),
      decoration: BoxDecoration(
        color: AppColor.surface,
        border: Border.all(color: AppColor.hairline),
        borderRadius: BorderRadius.circular(AppRadius.sheet),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _FormTitle(title: words.addFormTitle, step: words.addFormStep),
          const Divider(height: AppSpace.m, color: AppColor.hairline),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            spacing: AppSpace.s,
            children: [
              ExcludeSemantics(
                child: Text(
                  words.isinLookupLabel,
                  style: AppText.caption.copyWith(color: AppColor.slate),
                ),
              ),
              if (live.count > 0) IsinCounter(live, known: known),
            ],
          ),
          const SizedBox(height: AppSpace.xs),
          _FieldAndFetch(
            field: AppTextField(
              controller: isin,
              focus: isinFocus,
              spokenName: words.isin,
              wrong: error != null,
              capitals: true,
              action: TextInputAction.search,
              onChanged: ref.read(isinLookupProvider.notifier).edited,
              onSubmitted: () => _fetch(ref),
              clearName: words.clearIsin,
              onClear: view.canClear(isin.text)
                  ? ref.read(isinLookupProvider.notifier).cleared
                  : null,
            ),
            fetch: FilledButton(
              onPressed: view.canFetch ? () => _fetch(ref) : null,
              child: Text(words.fetch),
            ),
          ),
          if (error != null)
            IsinNote(error, icon: Icons.error_outline, color: AppColor.error),
          if (view.facts?.isin != cleanIsin(isin.text))
            IsinCompany(live, warn: error == null),
          if (live.bonds.isNotEmpty)
            CompanyBondList(
              company: live.company!,
              bonds: live.bonds,
              onUse: (chosen) => _use(ref, chosen),
            ),
          const SizedBox(height: AppSpace.s),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: LookupStatus(view: view, onRetry: () => _fetch(ref)),
          ),
          if (view.stage == LookupStage.found && view.facts != null)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: RiskSummary(view.facts!),
            ),
          if (hints.isNotEmpty) const SizedBox(height: AppSpace.s),
          IsinHints(
            hints: hints,
            companies: companies,
            onUse: (hint) => _use(ref, hint),
          ),
          BondFactsView(facts: view.facts, typed: typed),
          TargetFields(typed),
        ],
      ),
    );
  }
}

class _FormTitle extends StatelessWidget {
  const _FormTitle({required this.title, required this.step});

  final String title;
  final String step;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      Expanded(
        child: Semantics(
          header: true,
          child: Text(
            title,
            style: AppText.button.copyWith(fontWeight: FontWeight.w700),
          ),
        ),
      ),
      Text(step, style: AppText.navCode.copyWith(color: AppColor.slate)),
    ],
  );
}

class _FieldAndFetch extends StatelessWidget {
  const _FieldAndFetch({required this.field, required this.fetch});

  static const _letters = 166.0;
  static const _around = 128.0;
  static const _isinWidth = 128.0;
  static const _paddingAndCross = 62.0;

  final Widget field;
  final Widget fetch;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final size = AppText.body.fontSize!;
      final growth = MediaQuery.textScalerOf(context).scale(size) / size;
      final needed = _letters * growth + _around;
      if (box.maxWidth < needed) {
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          spacing: AppSpace.s,
          children: [
            MediaQuery.withClampedTextScaling(
              maxScaleFactor: math.max(
                1,
                (box.maxWidth - _paddingAndCross) / _isinWidth,
              ),
              child: field,
            ),
            fetch,
          ],
        );
      }
      return Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        spacing: AppSpace.s,
        children: [
          Expanded(child: field),
          fetch,
        ],
      );
    },
  );
}
