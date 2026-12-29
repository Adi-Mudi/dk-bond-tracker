import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/usecases/isin_fixes.dart';
import 'package:app/l10n/app_localizations.dart';

class IsinHints extends StatelessWidget {
  const IsinHints({
    required this.hints,
    required this.companies,
    required this.onUse,
    super.key,
  });

  final List<IsinFix> hints;
  final BondCompanies companies;
  final ValueChanged<String> onUse;

  @override
  Widget build(BuildContext context) => hints.isEmpty
      ? const SizedBox.shrink()
      : Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          spacing: AppSpace.s,
          children: [
            Semantics(
              liveRegion: true,
              child: Text(
                AppLocalizations.of(context).didYouMean,
                style: AppText.caption,
              ),
            ),
            for (final hint in hints)
              _Hint(
                hint,
                company: companies.nameOf(hint.isin),
                onUse: () => onUse(hint.isin),
              ),
          ],
        );
}

class _Hint extends StatelessWidget {
  const _Hint(this.hint, {required this.company, required this.onUse});

  final IsinFix hint;
  final String? company;
  final VoidCallback onUse;

  String _reason(AppLocalizations words) {
    String sign(String of) =>
        int.tryParse(of) == null ? words.signLetter(of) : words.signNumber(of);
    final changes = hint.changes;
    return switch (hint.kind) {
      FixKind.lookAlike => [
        for (final (:place, :typed, :meant) in changes)
          words.hintPlace(place, sign(meant), sign(typed)),
      ].join('\n'),
      FixKind.swapped => words.hintSwapped(
        changes.first.place,
        changes.last.place,
      ),
      FixKind.extra => words.hintExtra(
        changes.single.place,
        sign(changes.single.typed),
      ),
      FixKind.missing => words.hintMissing(
        changes.single.place,
        sign(changes.single.meant),
      ),
      FixKind.inText => words.hintInText,
    };
  }

  @override
  Widget build(BuildContext context) {
    final changed = {
      for (final change in hint.changes)
        if (change.meant.isNotEmpty) change.place - 1,
    };
    return OutlinedButton(
      onPressed: onUse,
      style: OutlinedButton.styleFrom(
        minimumSize: const Size.fromHeight(AppSize.touch),
        padding: const EdgeInsets.all(AppSpace.s),
        alignment: AlignmentDirectional.centerStart,
        foregroundColor: AppColor.ink,
        side: const BorderSide(color: AppColor.accent),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text.rich(
            TextSpan(
              children: [
                for (final (at, sign) in hint.isin.split('').indexed)
                  TextSpan(
                    text: sign,
                    style: changed.contains(at)
                        ? const TextStyle(
                            color: AppColor.onAccent,
                            backgroundColor: AppColor.accent,
                            fontWeight: FontWeight.w700,
                          )
                        : null,
                  ),
              ],
            ),
            style: AppText.message
                .merge(isinStyle)
                .copyWith(backgroundColor: AppColor.isinSoft),
          ),
          Text(
            _reason(AppLocalizations.of(context)),
            style: AppText.caption.copyWith(
              color: AppColor.slate,
              fontFeatures: clearSigns,
            ),
          ),
          if (company case final name?)
            CompanyName(name, style: AppText.caption),
        ],
      ),
    );
  }
}
