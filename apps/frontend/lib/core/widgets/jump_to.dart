import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// Puts the cursor in a text field and brings the field into view.
void jumpTo(FocusNode field) {
  // Flutter scrolls only when the cursor arrives, not when it is there already.
  if (field.hasFocus) {
    final box = field.context!.findRenderObject()! as RenderBox;
    box.showOnScreen(
      rect: (Offset.zero & box.size).inflate(AppSpace.l),
      duration: Durations.short2,
      curve: Curves.fastOutSlowIn,
    );
  }
  field.requestFocus();
}
