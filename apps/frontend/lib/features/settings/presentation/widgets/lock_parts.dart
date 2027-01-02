import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/page_look.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/l10n/app_localizations.dart';

/// The text styles of the page, with the line height of the locked page.
abstract final class LockText {
  static final title = pageText(AppText.messageStrong);
  static final heading = pageText(AppText.heading, FontWeight.w700);
  static final body = pageText(AppText.body);
  static final bodyStrong = pageText(AppText.body, FontWeight.w500);
  static final cardTitle = pageText(AppText.bar);
  static final help = pageText(AppText.help).copyWith(color: AppColor.slate);
}

/// "13:15", or "3 Jan, 06:15" on another day than [now], by the clock of the phone.
String endWords(DateTime end, DateTime now) {
  final at = end.toLocal();
  String two(int value) => '$value'.padLeft(2, '0');
  final time = '${two(at.hour)}:${two(at.minute)}';
  return DateUtils.isSameDay(at, now.toLocal())
      ? time
      : '${shortDayWords(at)}, $time';
}

/// Back and the name of the page.
class SettingsBar extends StatelessWidget {
  const SettingsBar({required this.onBack, super.key});

  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      constraints: const BoxConstraints(minHeight: AppSize.bar),
      padding: const EdgeInsets.symmetric(horizontal: AppSpace.xs),
      decoration: const BoxDecoration(
        color: AppColor.surface,
        border: Border(bottom: BorderSide(color: AppColor.hairline)),
      ),
      child: Row(
        spacing: AppSpace.xs,
        children: [
          IconButton(
            tooltip: words.back,
            onPressed: onBack,
            color: AppColor.ink,
            constraints: const BoxConstraints.tightFor(
              width: AppSize.touch,
              height: AppSize.touch,
            ),
            icon: const Icon(Icons.arrow_back),
          ),
          Expanded(
            child: Semantics(
              header: true,
              child: Text(words.pageSettings, style: AppText.bar),
            ),
          ),
        ],
      ),
    );
  }
}

/// The switch of the app lock. The name beside it belongs to it.
class LockSwitch extends StatelessWidget {
  const LockSwitch({required this.isOn, required this.onTap, super.key});

  final bool isOn;
  final VoidCallback onTap;

  static const _knob = 20.0;
  static const _rim = 3.0;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    toggled: isOn,
    label: AppLocalizations.of(context).lockRow,
    child: InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(AppRadius.button),
      child: SizedBox.square(
        dimension: AppSize.touch,
        child: Center(
          child: AnimatedContainer(
            duration: MediaQuery.disableAnimationsOf(context)
                ? Duration.zero
                : Durations.short4,
            height: _knob + 2 * _rim,
            padding: const EdgeInsets.all(_rim),
            alignment: isOn
                ? AlignmentDirectional.centerEnd
                : AlignmentDirectional.centerStart,
            decoration: BoxDecoration(
              color: isOn ? AppColor.accent : AppColor.slate,
              borderRadius: BorderRadius.circular(_knob),
            ),
            child: Container(
              width: _knob,
              decoration: const BoxDecoration(
                color: AppColor.surface,
                shape: BoxShape.circle,
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

/// A button without a line, as in the windows of the page.
class LockLink extends StatelessWidget {
  const LockLink(this.text, {required this.onTap, super.key});

  final String text;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => TextButton(
    style: TextButton.styleFrom(
      foregroundColor: AppColor.accent,
      minimumSize: const Size.square(AppSize.touch),
      textStyle: AppText.button,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(AppRadius.button)),
      ),
    ),
    onPressed: onTap,
    child: Text(text, textAlign: TextAlign.center),
  );
}
