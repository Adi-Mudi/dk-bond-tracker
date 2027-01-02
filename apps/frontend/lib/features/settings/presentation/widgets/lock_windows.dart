import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/settings/domain/entities/lock_setting.dart';
import 'package:app/features/settings/presentation/state/lock_desk.dart';
import 'package:app/features/settings/presentation/widgets/lock_parts.dart';
import 'package:app/l10n/app_localizations.dart';

/// The two cards of the first question.
enum LockWay { pause, off }

/// Each window gives its answer, or null for Cancel, Back and a tap beside it.
Future<LockWay?> askLockWay(BuildContext context) =>
    _open(context, const _Ways());

/// The minutes of the pause.
Future<int?> askPause(BuildContext context) => _open(context, const _Pause());

Future<bool?> askOff(BuildContext context) => _open(context, const _Off());

Future<T?> _open<T>(BuildContext context, Widget child) =>
    showModalBottomSheet<T>(
      context: context,
      useRootNavigator: true,
      isScrollControlled: true,
      backgroundColor: AppColor.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(AppRadius.sheet),
        ),
      ),
      builder: (context) => Padding(
        padding: MediaQuery.viewInsetsOf(context),
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(AppSpace.l),
            child: child,
          ),
        ),
      ),
    );

/// A second tap while the window closes must not close the page below it.
void _close<T>(BuildContext context, [T? answer]) {
  if (ModalRoute.of(context)?.isCurrent ?? false) {
    Navigator.pop(context, answer);
  }
}

class _Title extends StatelessWidget {
  const _Title(this.text);

  final String text;

  @override
  Widget build(BuildContext context) => Semantics(
    header: true,
    child: Text(text, style: LockText.heading, textAlign: TextAlign.center),
  );
}

class _Ways extends StatelessWidget {
  const _Ways();

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Title(words.lockOffQuestion),
        const SizedBox(height: AppSpace.m),
        _WayCard(
          sign: Icons.pause_circle_outline,
          title: words.lockPause,
          help: words.lockPauseHelp,
          front: AppColor.warning,
          back: AppColor.warningSoft,
          onTap: () => _close(context, LockWay.pause),
        ),
        const SizedBox(height: AppSpace.m),
        _WayCard(
          sign: Icons.lock_open_outlined,
          title: words.lockOff,
          help: words.lockOffHelp,
          front: AppColor.error,
          back: AppColor.errorSoft,
          onTap: () => _close(context, LockWay.off),
        ),
        const SizedBox(height: AppSpace.s),
        LockLink(words.cancel, onTap: () => _close<LockWay>(context)),
      ],
    );
  }
}

class _WayCard extends StatelessWidget {
  const _WayCard({
    required this.sign,
    required this.title,
    required this.help,
    required this.front,
    required this.back,
    required this.onTap,
  });

  final IconData sign;
  final String title;
  final String help;
  final Color front;
  final Color back;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Semantics(
      button: true,
      child: Material(
        color: back,
        shape: RoundedRectangleBorder(
          side: BorderSide(color: front),
          borderRadius: BorderRadius.circular(AppRadius.card),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(AppSpace.m),
            child: Row(
              spacing: AppSpace.m,
              children: [
                Icon(sign, color: front, size: AppSize.avatar),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: LockText.cardTitle.copyWith(color: front),
                      ),
                      Text(help, style: LockText.help),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}

class _Pause extends ReadingStatefulWidget {
  const _Pause();

  @override
  ReadingState<_Pause> createState() => _PauseState();
}

class _PauseState extends ReadingState<_Pause> {
  static const _presets = [1, 2, 3];

  final _hours = TextEditingController();
  final _minutes = TextEditingController();

  /// The chosen length in hours; null while the owner types an own time.
  int? _preset = _presets.first;

  /// Keeps the time on the button right while the window stays open.
  late final Timer _clock = Timer.periodic(
    const Duration(seconds: 5),
    (_) => setState(() {}),
  );

  @override
  void initState() {
    super.initState();
    _clock.isActive;
  }

  @override
  void dispose() {
    _clock.cancel();
    _hours.dispose();
    _minutes.dispose();
    super.dispose();
  }

  void _choose(int hours) {
    FocusScope.of(context).unfocus();
    _hours.clear();
    _minutes.clear();
    setState(() => _preset = hours);
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final minutes = switch (_preset) {
      final hours? => hours * 60,
      null => pauseMinutes(_hours.text, _minutes.text),
    };
    final now = ref.read(lockClockProvider)();
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Title(words.lockPauseTitle),
        const SizedBox(height: AppSpace.xs),
        Text(words.lockPauseHow, style: LockText.help),
        const SizedBox(height: AppSpace.s),
        Container(
          padding: const EdgeInsets.all(AppSpace.xs),
          decoration: BoxDecoration(
            color: AppColor.canvas,
            borderRadius: BorderRadius.circular(AppRadius.card),
          ),
          child: Row(
            spacing: AppSpace.xs,
            children: [
              for (final hours in _presets)
                Expanded(
                  child: _Preset(
                    words.lockHours(hours),
                    isOn: hours == _preset,
                    onTap: () => _choose(hours),
                  ),
                ),
            ],
          ),
        ),
        const SizedBox(height: AppSpace.m),
        _ownTime(words),
        const SizedBox(height: AppSpace.xs),
        Semantics(
          liveRegion: minutes == null,
          child: Text(
            words.lockLongest,
            style: LockText.help.copyWith(
              color: minutes == null ? AppColor.error : null,
            ),
          ),
        ),
        const SizedBox(height: AppSpace.s),
        FilledButton(
          style: FilledButton.styleFrom(
            backgroundColor: AppColor.warning,
            disabledBackgroundColor: AppColor.hairline,
            disabledForegroundColor: AppColor.ink,
          ),
          onPressed: minutes == null ? null : () => _close(context, minutes),
          child: Text(
            minutes == null
                ? words.lockPause
                : words.lockPauseUntil(
                    endWords(now.add(Duration(minutes: minutes)), now),
                  ),
            textAlign: TextAlign.center,
          ),
        ),
        LockLink(words.cancel, onTap: () => _close<int>(context)),
      ],
    );
  }

  Widget _ownTime(AppLocalizations words) {
    final name = Text(words.lockCustom, style: LockText.body);
    final boxes = Wrap(
      spacing: AppSpace.s,
      runSpacing: AppSpace.s,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        _box(_hours, words.lockHoursField, words.lockHoursUnit),
        _box(_minutes, words.lockMinutesField, words.lockMinutesUnit),
      ],
    );
    return largeLetters(context)
        ? Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            spacing: AppSpace.xs,
            children: [name, boxes],
          )
        : Row(
            children: [
              Expanded(child: name),
              boxes,
            ],
          );
  }

  Widget _box(TextEditingController text, String spoken, String unit) {
    OutlineInputBorder line(Color color) => OutlineInputBorder(
      borderRadius: BorderRadius.circular(AppRadius.button),
      borderSide: BorderSide(color: color),
    );
    return Row(
      mainAxisSize: MainAxisSize.min,
      spacing: AppSpace.s,
      children: [
        ConstrainedBox(
          constraints: BoxConstraints(
            minHeight: AppSize.touch,
            maxWidth: MediaQuery.textScalerOf(context).scale(AppSize.touch),
          ),
          child: Semantics(
            label: spoken,
            child: TextField(
              controller: text,
              onChanged: (_) => setState(() => _preset = null),
              keyboardType: TextInputType.number,
              textAlign: TextAlign.center,
              style: AppText.bar.copyWith(fontWeight: FontWeight.w500),
              inputFormatters: [
                FilteringTextInputFormatter.digitsOnly,
                LengthLimitingTextInputFormatter(2),
              ],
              decoration: InputDecoration(
                contentPadding: const EdgeInsets.symmetric(vertical: 14),
                enabledBorder: line(AppColor.cardLine),
                focusedBorder: line(AppColor.accent),
              ),
            ),
          ),
        ),
        ExcludeSemantics(child: Text(unit, style: LockText.body)),
      ],
    );
  }
}

/// One of the three lengths.
class _Preset extends StatelessWidget {
  const _Preset(this.text, {required this.isOn, required this.onTap});

  final String text;
  final bool isOn;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    button: true,
    inMutuallyExclusiveGroup: true,
    selected: isOn,
    child: Material(
      color: isOn ? AppColor.warning : AppColor.canvas,
      borderRadius: BorderRadius.circular(AppRadius.button),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(AppRadius.button),
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: AppSize.touch),
          child: Center(
            heightFactor: 1,
            child: Text(
              text,
              textAlign: TextAlign.center,
              style: AppText.pill.copyWith(
                color: isOn ? AppColor.onAccent : AppColor.slate,
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class _Off extends StatelessWidget {
  const _Off();

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        _Title(words.lockOffQuestion),
        for (final text in [
          words.lockOffFirst,
          words.lockOffSecond,
          words.lockOffThird,
        ])
          Text(text, style: LockText.body),
        FilledButton(
          style: FilledButton.styleFrom(backgroundColor: AppColor.error),
          onPressed: () => _close(context, true),
          child: Text(words.lockOff),
        ),
        LockLink(words.lockKeep, onTap: () => _close<bool>(context)),
      ],
    );
  }
}
