import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// A name on the left and its value on the right.
class NameAndValue extends StatelessWidget {
  const NameAndValue(this.name, this.value, {this.spoken, super.key});

  final String name;
  final String value;
  final String? spoken;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: AppSpace.s,
      children: [
        Expanded(
          child: Text(
            name,
            style: AppText.help.copyWith(color: AppColor.slate),
          ),
        ),
        Expanded(
          child: Text(
            value,
            semanticsLabel: spoken,
            textAlign: TextAlign.end,
            style: AppText.help.copyWith(fontWeight: FontWeight.w600),
          ),
        ),
      ],
    ),
  );
}
