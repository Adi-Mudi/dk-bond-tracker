import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/frame_state.dart';
import 'package:app/l10n/app_localizations.dart';

/// Sync status and button: time of the last fetch, turning while it runs, red after a failure (AF-A3 to AF-A5).
class SyncPill extends StatefulWidget {
  const SyncPill({required this.state, this.onTap, super.key});

  final FrameState state;
  final VoidCallback? onTap;

  @override
  State<SyncPill> createState() => _SyncPillState();
}

class _SyncPillState extends State<SyncPill>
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
  void didUpdateWidget(SyncPill old) {
    super.didUpdateWidget(old);
    _update();
  }

  @override
  void dispose() {
    _turn.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final status = widget.state.sync;
    final running = status == SyncStatus.running;
    final failed = status == SyncStatus.failed;
    final label = running
        ? words.syncRunning
        : widget.state.lastFetched ?? words.syncNever;
    final color = failed ? AppColor.error : AppColor.accent;
    return Semantics(
      button: true,
      enabled: widget.onTap != null && !running,
      label: '${failed ? words.syncFailed : words.syncNow}, $label',
      excludeSemantics: true,
      onTap: running ? null : widget.onTap,
      child: InkWell(
        onTap: running ? null : widget.onTap,
        borderRadius: BorderRadius.circular(AppSize.touch),
        child: SizedBox(
          height: AppSize.touch,
          child: FittedBox(
            fit: BoxFit.scaleDown,
            child: Container(
              padding: const EdgeInsets.symmetric(
                horizontal: AppSpace.s,
                vertical: AppSpace.xs,
              ),
              decoration: ShapeDecoration(
                color: failed
                    ? AppColor.errorSoft.withValues(alpha: 0.6)
                    : AppColor.canvas,
                shape: StadiumBorder(
                  side: BorderSide(
                    color: failed
                        ? AppColor.error.withValues(alpha: 0.25)
                        : AppColor.hairline,
                  ),
                ),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  RotationTransition(
                    turns: _turn,
                    child: Badge(
                      isLabelVisible: failed,
                      smallSize: AppSize.dot,
                      child: Icon(
                        Icons.sync,
                        size: AppSize.iconSmall,
                        color: color,
                      ),
                    ),
                  ),
                  const SizedBox(width: AppSpace.xs),
                  Text(
                    label,
                    style: failed
                        ? AppText.navCodeStrong.copyWith(color: AppColor.error)
                        : AppText.navCode.copyWith(color: AppColor.slate),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
