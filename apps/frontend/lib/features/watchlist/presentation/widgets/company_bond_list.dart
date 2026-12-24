import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/domain/entities/company_bonds.dart';
import 'package:app/l10n/app_localizations.dart';

const _first = 5;

class CompanyBondList extends StatelessWidget {
  const CompanyBondList({
    required this.company,
    required this.bonds,
    required this.onUse,
    super.key,
  });

  final String company;
  final List<CompanyBond> bonds;
  final ValueChanged<String> onUse;

  Future<void> _showAll(BuildContext context) async {
    FocusManager.instance.primaryFocus?.unfocus();
    final isin = await showModalBottomSheet<String>(
      context: context,
      backgroundColor: AppColor.surface,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) => _AllBonds(company: company, bonds: bonds),
    );
    if (isin != null) onUse(isin);
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.s),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (final bond in bonds.take(_first))
            _BondRow(bond, onTap: () => onUse(bond.isin)),
          if (bonds.length > _first)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: TextButton(
                style: TextButton.styleFrom(
                  foregroundColor: AppColor.accent,
                  minimumSize: const Size(AppSize.touch, AppSize.touch),
                ),
                onPressed: () => _showAll(context),
                child: Text(words.showAllBonds(bonds.length)),
              ),
            ),
          const SizedBox(height: AppSpace.xs),
          Text(
            words.bondNotInList,
            style: AppText.caption.copyWith(color: AppColor.slate),
          ),
        ],
      ),
    );
  }
}

class _AllBonds extends StatelessWidget {
  const _AllBonds({required this.company, required this.bonds});

  final String company;
  final List<CompanyBond> bonds;

  @override
  Widget build(BuildContext context) => DraggableScrollableSheet(
    expand: false,
    initialChildSize: 0.7,
    maxChildSize: 0.95,
    builder: (context, scroll) => Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
          child: Semantics(
            header: true,
            child: Text(
              AppLocalizations.of(context).companyBonds(company, bonds.length),
              style: AppText.button,
            ),
          ),
        ),
        const SizedBox(height: AppSpace.s),
        Expanded(
          child: ListView.builder(
            controller: scroll,
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
            itemCount: bonds.length,
            itemBuilder: (context, at) => _BondRow(
              bonds[at],
              onTap: () => Navigator.pop(context, bonds[at].isin),
            ),
          ),
        ),
      ],
    ),
  );
}

class _BondRow extends StatelessWidget {
  const _BondRow(this.bond, {required this.onTap});

  final CompanyBond bond;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final details = [
      if (bond.rate case final rate?) '${percent(rate)}%',
      if (bond.maturity case final day?) dayWords(day),
    ].join(' · ');
    return MergeSemantics(
      child: Semantics(
        button: true,
        child: InkWell(
          onTap: onTap,
          child: Container(
            constraints: const BoxConstraints(minHeight: AppSize.touch),
            padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
            alignment: AlignmentDirectional.centerStart,
            decoration: const BoxDecoration(
              border: Border(bottom: BorderSide(color: AppColor.hairline)),
            ),
            child: Wrap(
              spacing: AppSpace.s,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                Text(
                  bond.isin,
                  style: AppText.button.copyWith(fontFeatures: clearSigns),
                ),
                Text(
                  details,
                  style: AppText.caption.copyWith(color: AppColor.slate),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
