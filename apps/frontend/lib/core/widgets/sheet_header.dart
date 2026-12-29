import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

class SheetHeader extends StatelessWidget {
  const SheetHeader(this.title, {this.child, super.key});

  final String title;

  /// Another look for the title.
  final Widget? child;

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
            child: child == null
                ? Text(title, style: AppText.button)
                : Align(
                    alignment: AlignmentDirectional.centerStart,
                    child: child,
                  ),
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
