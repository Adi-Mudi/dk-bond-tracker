---
name: testing-waydroid-headless
description: RETIRED 2026-12-06. Waydroid/old Chaquopy app is abandoned — use the official Flutter Android build with adb only (AGENTS.md Q8/Q10). Do not run Waydroid session commands.
---

# Testing Waydroid Headless — RETIRED

**Retired 2026-12-06 (developer ruling).** The project no longer uses Waydroid or the old Chaquopy Android app.

## Current path
- Official **Flutter Android build** only
- Device/emulator via **adb**
- Install once per delivery; `adb shell pm clear <package>` between runs (Q8)
- Visible screen for staging (Q10); headless only for quick endpoint checks
- Old runbook `docs/waydroid_headless_runbook.json` deleted — do not recreate

If a task mentions Waydroid, stop and use the Flutter Android adb path instead.
