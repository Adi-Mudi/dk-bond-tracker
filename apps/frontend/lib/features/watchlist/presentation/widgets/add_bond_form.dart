import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/isin_hints.dart';
import 'package:app/features/watchlist/presentation/widgets/lookup_status.dart';
import 'package:app/l10n/app_localizations.dart';

class AddBondForm extends ConsumerWidget {
  const AddBondForm({required this.isin, super.key});
  final TextEditingController isin;

  void _fetch(WidgetRef ref) {
    if (!ref.read(isinLookupProvider).canFetch) return;
    final typed = cleanIsin(isin.text);
    if (isValidIsin(typed)) {
      isin.text = typed;
      FocusManager.instance.primaryFocus?.unfocus();
    }
    ref.read(isinLookupProvider.notifier).fetch(typed).ignore();
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final words = AppLocalizations.of(context);
    final view = ref.watch(isinLookupProvider);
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
          ExcludeSemantics(
            child: Text(
              words.isinLookupLabel,
              style: AppText.caption.copyWith(color: AppColor.slate),
            ),
          ),
          const SizedBox(height: AppSpace.xs),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: ListenableBuilder(
                  listenable: isin,
                  builder: (context, _) => AppTextField(
                    controller: isin,
                    spokenName: words.isin,
                    error: switch (view.stage) {
                      LookupStage.invalid => words.isinInvalid,
                      LookupStage.mistyped => words.isinMistyped,
                      _ => null,
                    },
                    capitals: true,
                    action: TextInputAction.search,
                    onChanged: ref.read(isinLookupProvider.notifier).edited,
                    onSubmitted: () => _fetch(ref),
                    clearName: words.clearIsin,
                    onClear: view.canClear(isin.text)
                        ? ref.read(isinLookupProvider.notifier).cleared
                        : null,
                  ),
                ),
              ),
              const SizedBox(width: AppSpace.s),
              FilledButton(
                onPressed: view.canFetch ? () => _fetch(ref) : null,
                child: Text(words.fetch),
              ),
            ],
          ),
          const SizedBox(height: AppSpace.s),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: LookupStatus(view: view, onRetry: () => _fetch(ref)),
          ),
          if (view.hints.isNotEmpty) const SizedBox(height: AppSpace.s),
          IsinHints(
            hints: view.hints,
            onUse: (hint) {
              isin.text = hint;
              _fetch(ref);
            },
          ),
          BondFactsView(facts: view.facts),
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
