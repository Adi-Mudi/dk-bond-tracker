import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

class SheetHeader extends StatelessWidget {
  const SheetHeader(this.title, {super.key});

  final String title;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsetsDirectional.only(
      start: AppSpace.m,
      end: AppSpace.xs,
    ),
    child: Row(
      children: [
        Expanded(
          child: Semantics(
            header: true,
            child: Text(title, style: AppText.button),
          ),
        ),
        IconButton(
          tooltip: AppLocalizations.of(context).close,
          onPressed: () => Navigator.pop(context),
          constraints: const BoxConstraints.tightFor(
            width: AppSize.touch,
            height: AppSize.touch,
          ),
          icon: const Icon(Icons.close, color: AppColor.slate),
        ),
      ],
    ),
  );
}
