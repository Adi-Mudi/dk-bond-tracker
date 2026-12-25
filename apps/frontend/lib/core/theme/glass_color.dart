import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// Colours of the glass name: green at 0, red (an alert is not read) at 1.
class GlassColor {
  const GlassColor(this.red);

  final double red;

  Color _mix(Color green, Color alarm) => Color.lerp(green, alarm, red)!;

  Color _shade(double green, double light) => _mix(
    Color.alphaBlend(
      AppColor.accent.withValues(alpha: green),
      AppColor.surface,
    ),
    Color.alphaBlend(AppColor.surface.withValues(alpha: light), AppColor.alarm),
  );

  Color get letter => _mix(AppColor.ink, AppColor.onAccent);
  Color get sign => _mix(AppColor.accent, AppColor.surface);
  Color get signText => _mix(AppColor.onAccent, AppColor.alarm);
  Color get edge => _shade(0.35, 0);
  Color get glow => _mix(
    AppColor.accent.withValues(alpha: 0.18),
    AppColor.alarm.withValues(alpha: 0.45),
  );
  List<Color> get glass => [
    _shade(0, 0.12),
    _shade(0.15, 0.05),
    _shade(0.24, 0),
    _shade(0.11, 0.04),
  ];
}
