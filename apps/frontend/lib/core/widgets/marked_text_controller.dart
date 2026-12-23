import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

class MarkedTextController extends TextEditingController {
  MarkedTextController(this.wrongPart);

  final ({int from, int to})? Function(String text) wrongPart;

  @override
  TextSpan buildTextSpan({
    required BuildContext context,
    required bool withComposing,
    TextStyle? style,
  }) {
    final wrong = wrongPart(text);
    if (wrong == null) {
      return super.buildTextSpan(
        context: context,
        style: style,
        withComposing: withComposing,
      );
    }
    return TextSpan(
      style: style,
      children: [
        TextSpan(text: text.substring(0, wrong.from)),
        TextSpan(
          text: text.substring(wrong.from, wrong.to),
          style: const TextStyle(
            color: AppColor.onAccent,
            backgroundColor: AppColor.error,
            fontWeight: FontWeight.w700,
          ),
        ),
        TextSpan(text: text.substring(wrong.to)),
      ],
    );
  }
}
