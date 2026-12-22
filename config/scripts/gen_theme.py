"""Writes apps/frontend/lib/core/theme/app_theme.dart from design/frontend/tokens.json. --check exits 1 when it is stale."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = json.loads((ROOT / "design/frontend/tokens.json").read_text(encoding="utf-8"))
OUT = ROOT / "apps/frontend/lib/core/theme/app_theme.dart"


def group(name, about, rows):
    return f"/// {about}\nabstract final class {name} {{\n" + "".join(f"  static const {r};\n" for r in rows) + "}\n"


color = [f"{k} = Color(0xFF{v[1:].upper()})" for k, v in T["color"].items()]
text = [
    f"{k} = TextStyle(\n    fontFamily: '{T['font'][v.get('font', 'text')]}',\n    fontSize: {v['size']},\n"
    f"    fontWeight: FontWeight.w{v['weight']},\n    letterSpacing: 0,\n  )"
    for k, v in T["text"].items()
]
number = {n: [f"double {k} = {v}" for k, v in T[n].items()] for n in ("space", "size", "radius")}
BODY = f"""// Written by config/scripts/gen_theme.py from design/frontend/tokens.json: do not edit.
import 'package:flutter/material.dart';

{group("AppColor", "Colours of the locked theme Nordic Mist.", color)}
{group("AppText", "Text styles; pages never set a size themselves.", [*text, f"codeFont = '{T['font']['code']}'"])}
{group("AppSpace", "Gaps between things.", number["space"])}
{group("AppSize", "Fixed sizes.", number["size"])}
{group("AppRadius", "Round corners.", number["radius"])}
/// The one theme of the app.
final ThemeData appTheme = ThemeData(
  fontFamily: '{T["font"]["text"]}',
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
"""
if "--check" in sys.argv:
    android = (ROOT / "apps/frontend/android/app/src/main/res/values/colors.xml").read_text(encoding="utf-8")
    ok = (
        OUT.exists() and OUT.read_text(encoding="utf-8") == BODY and f'name="canvas">{T["color"]["canvas"]}<' in android
    )
    print("app theme:", "fresh" if ok else "stale: run config/scripts/gen_theme.py")
    sys.exit(not ok)
OUT.write_text(BODY, encoding="utf-8")
print("app theme written")
