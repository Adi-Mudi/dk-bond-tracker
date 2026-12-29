import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/frame_state.dart';
import 'package:app/l10n/app_localizations.dart';

class SyncButton extends StatefulWidget {
  const SyncButton({required this.state, this.onTap, super.key});

  final FrameState state;
  final VoidCallback? onTap;

  @override
  State<SyncButton> createState() => _SyncButtonState();
}

class _SyncButtonState extends State<SyncButton>
    with SingleTickerProviderStateMixin {
  late final _turn = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 1),
  );

  void _update() {
    final move =
        widget.state.sync == SyncStatus.running &&
        !MediaQuery.disableAnimationsOf(context);
    if (move && !_turn.isAnimating) _turn.repeat();
    if (!move) _turn.reset();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _update();
  }

  @override
  void didUpdateWidget(SyncButton old) {
    super.didUpdateWidget(old);
    _update();
  }

  @override
  void dispose() {
    _turn.dispose();
    super.dispose();
  }

  static String _words(AppLocalizations words, Duration since) =>
      switch (since) {
        _ when since.inMinutes < 1 => words.timeNow,
        _ when since.inHours < 1 => words.timeMinutes(since.inMinutes),
        _ when since.inDays < 1 => words.timeHours(since.inHours),
        _ => words.timeDays(since.inDays),
      };

  static String _short(AppLocalizations words, Duration since) =>
      since.inDays < 1
      ? words.shortHours(since.inHours)
      : words.shortDays(since.inDays);

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final since = widget.state.sinceSync;
    final time = since == null ? null : _words(words, since);
    final (name, color, sign) = switch (widget.state.sync) {
      SyncStatus.running => (words.syncRunning, AppColor.accent, null),
      SyncStatus.failed => (
        time == null ? words.syncFailed : words.syncFailedLast(time),
        AppColor.alarm,
        const _Sign.icon(Icons.close, AppColor.alarm),
      ),
      SyncStatus.idle => switch (widget.state.age) {
        SyncAge.never => (
          widget.state.bondsSaved ? words.syncFirst : words.syncNothing,
          AppColor.slate.withValues(alpha: 0.7),
          null,
        ),
        SyncAge.fresh => (
          words.syncDone(time!),
          AppColor.success,
          const _Sign.icon(Icons.check, AppColor.success),
        ),
        SyncAge.old => (
          words.syncDone(time!),
          AppColor.slate,
          _Sign.text(_short(words, since!), AppColor.notice, AppColor.ink),
        ),
        SyncAge.veryOld => (
          words.syncDone(time!),
          AppColor.slate,
          _Sign.text(_short(words, since!), AppColor.alarm, AppColor.onAccent),
        ),
      },
    };
    final running = widget.state.sync == SyncStatus.running;
    return IconButton(
      tooltip: widget.onTap == null && !running ? words.syncSoon : name,
      onPressed: running ? null : widget.onTap,
      iconSize: AppSize.icon,
      color: color,
      disabledColor: color,
      constraints: const BoxConstraints.tightFor(
        width: AppSize.touch,
        height: AppSize.touch,
      ),
      padding: EdgeInsets.zero,
      icon: SizedBox.square(
        dimension: AppSize.touch,
        child: Stack(
          alignment: Alignment.center,
          children: [
            RotationTransition(turns: _turn, child: const Icon(Icons.sync)),
            if (sign != null)
              Positioned(
                top: AppSpace.xs,
                right: 0,
                child: ExcludeSemantics(child: sign),
              ),
          ],
        ),
      ),
    );
  }
}

class _Sign extends StatelessWidget {
  const _Sign.icon(this.icon, this.color)
    : text = '',
      front = AppColor.onAccent;
  const _Sign.text(this.text, this.color, this.front) : icon = null;

  final IconData? icon;
  final String text;
  final Color color;
  final Color front;

  @override
  Widget build(BuildContext context) => Container(
    constraints: const BoxConstraints(
      minWidth: AppSize.iconSmall,
      minHeight: AppSize.iconSmall,
    ),
    padding: const EdgeInsets.symmetric(horizontal: AppSpace.xxs + 1),
    decoration: ShapeDecoration(color: color, shape: const StadiumBorder()),
    child: icon == null
        ? Text(
            text,
            style: AppText.navActive.copyWith(color: front, height: 16 / 11),
          )
        : Icon(icon, size: AppSize.sign, color: front),
  );
}
