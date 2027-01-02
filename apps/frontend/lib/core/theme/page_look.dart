import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// Parts of the look that the pages of the bought and of the watched bonds
/// share.
///
/// The box behind a word on the card of a bond that is over.
final dimTag = Color.alphaBlend(
  AppColor.slate.withValues(alpha: 0.11),
  AppColor.canvas,
);

/// The card of a bond that is over.
final endedCard = Color.alphaBlend(
  AppColor.cardBand.withValues(alpha: 0.5),
  AppColor.canvas,
);

/// How often a bond pays, inside a line or a box (WL-D12).
const cycleStyle = TextStyle(
  color: AppColor.cycle,
  backgroundColor: AppColor.cycleSoft,
);

/// A text style with the line height of these pages.
TextStyle pageText(TextStyle style, [FontWeight? weight]) => style.copyWith(
  height: 1.45,
  fontWeight: weight,
  leadingDistribution: TextLeadingDistribution.even,
);
