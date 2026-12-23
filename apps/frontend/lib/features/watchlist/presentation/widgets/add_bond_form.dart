import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/lookup_status.dart';
import 'package:app/l10n/app_localizations.dart';

class AddBondForm extends ConsumerWidget {
  const AddBondForm({required this.isin, super.key});
  final TextEditingController isin;

  void _fetch(WidgetRef ref) {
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
                child: _IsinField(
                  controller: isin,
                  invalid: view.stage == LookupStage.invalid,
                  onChanged: ref.read(isinLookupProvider.notifier).edited,
                  onSubmitted: () => _fetch(ref),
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
          BondFactsView(
            facts: view.facts,
            amountsHidden: ref.watch(
              frameProvider.select((frame) => frame.amountsHidden),
            ),
          ),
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

class _IsinField extends StatelessWidget {
  const _IsinField({
    required this.controller,
    required this.invalid,
    required this.onChanged,
    required this.onSubmitted,
  });

  final TextEditingController controller;
  final bool invalid;
  final VoidCallback onChanged;
  final VoidCallback onSubmitted;

  OutlineInputBorder _border(Color color, [double width = 1]) =>
      OutlineInputBorder(
        borderSide: BorderSide(color: color, width: width),
        borderRadius: BorderRadius.circular(AppRadius.button),
      );

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Semantics(
      label: words.isin,
      child: TextField(
        controller: controller,
        onChanged: (_) => onChanged(),
        onSubmitted: (_) => onSubmitted(),
        autocorrect: false,
        enableSuggestions: false,
        textCapitalization: TextCapitalization.characters,
        textInputAction: TextInputAction.search,
        style: AppText.help,
        decoration: InputDecoration(
          filled: true,
          fillColor: AppColor.canvas,
          constraints: const BoxConstraints(minHeight: AppSize.touch),
          contentPadding: const EdgeInsets.symmetric(
            horizontal: 12,
            vertical: 14,
          ),
          enabledBorder: _border(AppColor.accent),
          focusedBorder: _border(AppColor.accent, 2),
          errorBorder: _border(AppColor.error),
          focusedErrorBorder: _border(AppColor.error, 2),
          errorText: invalid ? words.isinInvalid : null,
          errorStyle: AppText.caption.copyWith(color: AppColor.error),
          errorMaxLines: 6,
        ),
      ),
    );
  }
}
