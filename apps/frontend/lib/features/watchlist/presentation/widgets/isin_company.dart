import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/presentation/state/live_isin.dart';
import 'package:app/l10n/app_localizations.dart';

class IsinCompany extends StatelessWidget {
  const IsinCompany(this.live, {super.key});

  final LiveIsin live;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (live.company case final name?)
          _Note(
            live.bonds.isEmpty
                ? name
                : words.companyBonds(name, live.bonds.length),
            icon: Icons.business,
            color: AppColor.slate,
          ),
        if (live.unknownCompany case final code?)
          _Note(
            words.unknownCompany(code),
            icon: Icons.warning_amber,
            color: AppColor.warning,
            signs: clearSigns,
          ),
        if (live.unknownType case final type?)
          _Note(
            words.unknownType(type),
            icon: Icons.warning_amber,
            color: AppColor.warning,
            signs: clearSigns,
          ),
      ],
    );
  }
}

class _Note extends StatelessWidget {
  const _Note(this.text, {required this.icon, required this.color, this.signs});

  final String text;
  final IconData icon;
  final Color color;
  final List<FontFeature>? signs;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.s),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: AppSpace.xs,
      children: [
        Icon(icon, size: AppSize.iconSmall, color: color),
        Expanded(
          child: Semantics(
            liveRegion: true,
            child: Text(
              text,
              style: AppText.caption.copyWith(
                color: color,
                fontFeatures: signs,
              ),
            ),
          ),
        ),
      ],
    ),
  );
}
