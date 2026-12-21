import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations.dart';

enum SyncStatus { idle, running, failed }

/// What the top bar shows. Features fill it in; the frame only draws it.
@immutable
class FrameState {
  const FrameState({
    this.sync = SyncStatus.idle,
    this.lastFetched,
    this.amountsHidden = true,
    this.unreadAlerts = 0,
  });

  final SyncStatus sync;

  /// Words such as "2h ago"; null before the first fetch.
  final String? lastFetched;
  final bool amountsHidden;
  final int unreadAlerts;
}

/// The frame of every page: top bar, bottom menu and the round plus button (AF-A1 to AF-A11).
class AppFrame extends StatelessWidget {
  const AppFrame({
    required this.state,
    required this.selected,
    required this.onSelect,
    required this.onToggleAmounts,
    required this.onAlerts,
    required this.child,
    this.onSync,
    this.onAdd,
    super.key,
  });

  final FrameState state;

  /// Place in the bottom menu, 0 to 4.
  final int selected;
  final ValueChanged<int> onSelect;
  final VoidCallback onToggleAmounts;
  final VoidCallback onAlerts;
  final VoidCallback? onSync;

  /// Null on pages without the round button (WL-A5).
  final VoidCallback? onAdd;
  final Widget child;

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: AppColor.surface,
    resizeToAvoidBottomInset: true,
    body: SafeArea(
      child: Column(
        children: [
          _TopBar(this),
          Expanded(
            child: ColoredBox(
              color: AppColor.raised,
              child: Stack(
                children: [
                  Positioned.fill(child: child),
                  if (onAdd != null)
                    Positioned(
                      right: AppSpace.m,
                      bottom: AppSize.fabBottom - AppSize.bar,
                      child: FloatingActionButton(
                        onPressed: onAdd,
                        tooltip: AppLocalizations.of(context).addBond,
                        shape: const CircleBorder(),
                        child: const Icon(Icons.add, size: AppSize.iconAdd),
                      ),
                    ),
                ],
              ),
            ),
          ),
          _BottomMenu(selected: selected, onSelect: onSelect),
        ],
      ),
    ),
  );
}

/// Bars have a fixed height, so their text grows only a little with the phone's text size.
Widget _bar({required Border border, required Widget child}) =>
    MediaQuery.withClampedTextScaling(
      maxScaleFactor: 1.3,
      child: DecoratedBox(
        decoration: BoxDecoration(color: AppColor.surface, border: border),
        child: SizedBox(height: AppSize.bar, child: child),
      ),
    );

const _line = BorderSide(color: AppColor.hairline);

class _TopBar extends StatelessWidget {
  const _TopBar(this.frame);

  final AppFrame frame;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final state = frame.state;
    return _bar(
      border: const Border(bottom: _line),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
        child: Row(
          children: [
            Expanded(
              // On a small phone the name and the pill shrink; nothing is cut off.
              child: FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: Text(words.appName, style: AppText.bar),
              ),
            ),
            const SizedBox(width: AppSpace.s),
            Flexible(
              child: SyncPill(state: state, onTap: frame.onSync),
            ),
            _BarButton(
              tooltip: state.amountsHidden
                  ? words.showAmounts
                  : words.hideAmounts,
              onTap: frame.onToggleAmounts,
              child: Icon(
                state.amountsHidden
                    ? Icons.visibility_off_outlined
                    : Icons.visibility_outlined,
              ),
            ),
            _BarButton(
              tooltip: words.unreadAlerts(state.unreadAlerts),
              onTap: frame.onAlerts,
              child: Badge.count(
                count: state.unreadAlerts,
                isLabelVisible: state.unreadAlerts > 0,
                child: const Icon(Icons.notifications_outlined),
              ),
            ),
            const SizedBox(width: AppSpace.xs),
            ExcludeSemantics(
              child: CircleAvatar(
                radius: AppSize.avatar / 2,
                backgroundColor: AppColor.accent,
                foregroundColor: AppColor.onAccent,
                child: Text(words.ownerInitials, style: AppText.navActive),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _BarButton extends StatelessWidget {
  const _BarButton({
    required this.tooltip,
    required this.onTap,
    required this.child,
  });

  final String tooltip;
  final VoidCallback onTap;
  final Widget child;

  @override
  Widget build(BuildContext context) => IconButton(
    tooltip: tooltip,
    onPressed: onTap,
    iconSize: AppSize.icon,
    color: AppColor.slate,
    constraints: const BoxConstraints.tightFor(
      width: AppSize.touch,
      height: AppSize.touch,
    ),
    padding: EdgeInsets.zero,
    icon: child,
  );
}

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

class _BottomMenu extends StatelessWidget {
  const _BottomMenu({required this.selected, required this.onSelect});

  final int selected;
  final ValueChanged<int> onSelect;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final items = [
      (words.navDashboard, Icons.dashboard_outlined, Icons.dashboard),
      (words.navPortfolio, Icons.pie_chart_outline, Icons.pie_chart),
      (words.navWatchlist, Icons.visibility_outlined, Icons.visibility),
      (words.navGoals, Icons.flag_outlined, Icons.flag),
      (words.navMore, Icons.more_horiz, Icons.more_horiz),
    ];
    return _bar(
      border: const Border(top: _line),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (final (i, (label, icon, activeIcon)) in items.indexed)
            Expanded(
              child: Semantics(
                container: true,
                button: true,
                selected: i == selected,
                child: InkWell(
                  onTap: () => onSelect(i),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        i == selected ? activeIcon : icon,
                        size: AppSize.icon,
                        color: i == selected ? AppColor.accent : AppColor.slate,
                      ),
                      const SizedBox(height: AppSpace.xxs),
                      Text(
                        label,
                        maxLines: 1,
                        style: i == selected
                            ? AppText.navActive.copyWith(color: AppColor.accent)
                            : AppText.nav.copyWith(color: AppColor.slate),
                      ),
                    ],
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// The sheet behind "More": rows in the style of the Settings page. Gives back the chosen row.
Future<int?> showMoreSheet(BuildContext context) {
  final words = AppLocalizations.of(context);
  final rows = [
    (words.pageAlerts, Icons.notifications_outlined),
    (words.pageSearch, Icons.search),
    (words.pageSettings, Icons.settings_outlined),
    (words.pageAbout, Icons.info_outline),
  ];
  return showModalBottomSheet<int>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    backgroundColor: AppColor.surface,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(
        top: Radius.circular(AppRadius.sheet),
      ),
    ),
    builder: (context) => SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (final (i, (label, icon)) in rows.indexed) ...[
              if (i > 0)
                const Divider(
                  height: 1,
                  indent: AppSpace.m,
                  endIndent: AppSpace.m,
                ),
              ListTile(
                minTileHeight: AppSize.touch,
                leading: Icon(icon, size: AppSize.icon, color: AppColor.slate),
                title: Text(label, style: AppText.button),
                trailing: const Icon(
                  Icons.chevron_right,
                  size: AppSize.icon,
                  color: AppColor.slate,
                ),
                onTap: () => Navigator.pop(context, i),
              ),
            ],
          ],
        ),
      ),
    ),
  );
}
