import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// The small title of one part of a window or of Details.
class PartHeading extends StatelessWidget {
  const PartHeading(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.s),
    child: Semantics(
      header: true,
      child: Text(
        text,
        style: AppText.button.copyWith(
          color: AppColor.accent,
          fontWeight: FontWeight.w600,
        ),
      ),
    ),
  );
}
