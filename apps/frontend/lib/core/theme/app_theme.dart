// Written by config/scripts/gen_theme.py from design/frontend/tokens.json: do not edit.
import 'package:flutter/material.dart';

/// Colours of the locked theme Nordic Mist.
abstract final class AppColor {
  static const canvas = Color(0xFFEFF2F5);
  static const surface = Color(0xFFFFFFFF);
  static const raised = Color(0xFFF8FAFC);
  static const hairline = Color(0xFFCFD7E2);
  static const ink = Color(0xFF18212C);
  static const slate = Color(0xFF525F70);
  static const accent = Color(0xFF28595B);
  static const accentSoft = Color(0xFFE1EFEF);
  static const onAccent = Color(0xFFFFFFFF);
  static const error = Color(0xFF9C3B44);
  static const errorSoft = Color(0xFFFCE8E6);
  static const success = Color(0xFF28614E);
  static const successSoft = Color(0xFFE6F4EA);
  static const warning = Color(0xFF8C5409);
  static const warningSoft = Color(0xFFFEF3D6);
  static const notice = Color(0xFFFFC233);
  static const alarm = Color(0xFFC62828);
  static const isin = Color(0xFF2A4A9C);
  static const isinSoft = Color(0xFFE7EDFB);
  static const company = Color(0xFF5C5A12);
  static const companySoft = Color(0xFFF0EFCF);
  static const months = Color(0xFF6A3A93);
  static const monthsSoft = Color(0xFFF0E6F8);
  static const undo = Color(0xFF9FE0D6);
  static const cardLine = Color(0xFF7B8B9C);
  static const cardBand = Color(0xFFE3E9EE);
}

/// Text styles; pages never set a size themselves.
abstract final class AppText {
  static const title = TextStyle(
    fontFamily: 'Inter',
    fontSize: 24,
    fontWeight: FontWeight.w700,
    letterSpacing: 0,
  );
  static const brand = TextStyle(
    fontFamily: 'Inter',
    fontSize: 22,
    fontWeight: FontWeight.w600,
    letterSpacing: 0,
  );
  static const heading = TextStyle(
    fontFamily: 'Inter',
    fontSize: 18,
    fontWeight: FontWeight.w600,
    letterSpacing: 0,
  );
  static const message = TextStyle(
    fontFamily: 'Inter',
    fontSize: 15,
    fontWeight: FontWeight.w400,
    letterSpacing: 0,
  );
  static const messageStrong = TextStyle(
    fontFamily: 'Inter',
    fontSize: 15,
    fontWeight: FontWeight.w500,
    letterSpacing: 0,
  );
  static const body = TextStyle(
    fontFamily: 'Inter',
    fontSize: 14,
    fontWeight: FontWeight.w400,
    letterSpacing: 0,
  );
  static const button = TextStyle(
    fontFamily: 'Inter',
    fontSize: 14,
    fontWeight: FontWeight.w500,
    letterSpacing: 0,
  );
  static const pill = TextStyle(
    fontFamily: 'Inter',
    fontSize: 13,
    fontWeight: FontWeight.w500,
    letterSpacing: 0,
  );
  static const help = TextStyle(
    fontFamily: 'Inter',
    fontSize: 13,
    fontWeight: FontWeight.w400,
    letterSpacing: 0,
  );
  static const caption = TextStyle(
    fontFamily: 'Inter',
    fontSize: 12,
    fontWeight: FontWeight.w400,
    letterSpacing: 0,
  );
  static const micro = TextStyle(
    fontFamily: 'Inter',
    fontSize: 11,
    fontWeight: FontWeight.w400,
    letterSpacing: 0,
  );
  static const bar = TextStyle(
    fontFamily: 'Inter',
    fontSize: 16,
    fontWeight: FontWeight.w700,
    letterSpacing: 0,
  );
  static const nav = TextStyle(
    fontFamily: 'Inter',
    fontSize: 11,
    fontWeight: FontWeight.w500,
    letterSpacing: 0,
  );
  static const navCode = TextStyle(
    fontFamily: 'JetBrains Mono',
    fontSize: 11,
    fontWeight: FontWeight.w500,
    letterSpacing: 0,
  );
  static const navCodeStrong = TextStyle(
    fontFamily: 'JetBrains Mono',
    fontSize: 11,
    fontWeight: FontWeight.w600,
    letterSpacing: 0,
  );
  static const navActive = TextStyle(
    fontFamily: 'Inter',
    fontSize: 11,
    fontWeight: FontWeight.w700,
    letterSpacing: 0,
  );
  static const codeFont = 'JetBrains Mono';
}

/// Gaps between things.
abstract final class AppSpace {
  static const double xxs = 2;
  static const double xs = 4;
  static const double s = 8;
  static const double m = 16;
  static const double l = 24;
  static const double xl = 32;
}

/// Fixed sizes.
abstract final class AppSize {
  static const double touch = 48;
  static const double bar = 56;
  static const double startIcon = 96;
  static const double icon = 20;
  static const double iconSmall = 16;
  static const double iconAdd = 26;
  static const double dot = 6;
  static const double sign = 10;
  static const double ring = 38;
  static const double avatar = 28;
  static const double fabBottom = 104;
}

/// Round corners.
abstract final class AppRadius {
  static const double button = 10;
  static const double card = 12;
  static const double startIcon = 16;
  static const double sheet = 16;
}

/// The one theme of the app.
final ThemeData appTheme = ThemeData(
  fontFamily: 'Inter',
  scaffoldBackgroundColor: AppColor.canvas,
  colorScheme: const ColorScheme.light(
    primary: AppColor.accent,
    onPrimary: AppColor.onAccent,
    secondary: AppColor.accent,
    onSecondary: AppColor.onAccent,
    surface: AppColor.surface,
    onSurface: AppColor.ink,
    onSurfaceVariant: AppColor.slate,
    outline: AppColor.hairline,
    outlineVariant: AppColor.hairline,
    error: AppColor.error,
    onError: AppColor.onAccent,
    errorContainer: AppColor.errorSoft,
    onErrorContainer: AppColor.error,
  ),
  textTheme: const TextTheme(
    headlineSmall: AppText.title,
    titleLarge: AppText.brand,
    titleMedium: AppText.heading,
    bodyLarge: AppText.message,
    bodyMedium: AppText.body,
    bodySmall: AppText.caption,
    labelLarge: AppText.button,
    labelSmall: AppText.micro,
  ).apply(bodyColor: AppColor.ink, displayColor: AppColor.ink),
  floatingActionButtonTheme: const FloatingActionButtonThemeData(
    backgroundColor: AppColor.accent,
    foregroundColor: AppColor.onAccent,
  ),
  dividerColor: AppColor.hairline,
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(
      minimumSize: const Size(AppSize.touch, AppSize.touch),
      textStyle: AppText.button,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(AppRadius.button)),
      ),
    ),
  ),
);
