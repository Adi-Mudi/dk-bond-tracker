import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/features/watchlist/presentation/state/live_isin.dart';
import 'package:app/l10n/app_localizations.dart';

class IsinCompany extends StatelessWidget {
  const IsinCompany(this.live, {required this.warn, super.key});

  final LiveIsin live;
  final bool warn;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (live.company case final name?)
          IsinNote(
            live.bonds.isEmpty
                ? name
                : words.companyBonds(name, live.bonds.length),
            icon: Icons.business,
            color: AppColor.slate,
            company: name,
          ),
        if (live.unknownCompany case final code? when warn)
          IsinNote(
            words.unknownCompany(code),
            icon: Icons.warning_amber,
            color: AppColor.warning,
            signs: clearSigns,
          ),
        if (live.unknownType case final type? when warn)
          IsinNote(
            words.unknownType(type),
            icon: Icons.warning_amber,
            color: AppColor.warning,
            signs: clearSigns,
          ),
      ],
    );
  }
}

class IsinNote extends StatelessWidget {
  const IsinNote(
    this.text, {
    required this.icon,
    required this.color,
    this.signs,
    this.company,
    super.key,
  });

  final String text;
  final IconData icon;
  final Color color;
  final List<FontFeature>? signs;

  /// The company that [text] names.
  final String? company;

  @override
  Widget build(BuildContext context) {
    final style = AppText.caption.copyWith(color: color, fontFeatures: signs);
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.s),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        spacing: AppSpace.xs,
        children: [
          Icon(icon, size: AppSize.iconSmall, color: color),
          Expanded(
            child: Semantics(
              liveRegion: true,
              child: switch (company) {
                final name? => CompanyText(text, name: name, style: style),
                null => Text(text, style: style),
              },
            ),
          ),
        ],
      ),
    );
  }
}
