import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/l10n/app_localizations.dart';

/// Opens a window over the whole app. A tap beside it does not close it.
Future<T?> _open<T>(BuildContext context, Widget child, {double rise = 0}) =>
    showGeneralDialog<T>(
      context: context,
      barrierColor: PortfolioColor.shade,
      transitionDuration: MediaQuery.disableAnimationsOf(context)
          ? Duration.zero
          : Durations.medium1,
      pageBuilder: (context, _, _) => child,
      transitionBuilder: (context, shown, _, child) => FadeTransition(
        opacity: shown,
        child: AnimatedBuilder(
          animation: shown,
          builder: (context, child) => Transform.translate(
            offset: Offset(0, rise * (1 - shown.value)),
            child: child,
          ),
          child: child,
        ),
      ),
    );

/// A sheet from below, at most 94% high.
Future<void> openLowSheet(BuildContext context, Widget child) =>
    _open(context, _LowSheet(child), rise: 60);

class _LowSheet extends StatelessWidget {
  const _LowSheet(this.child);

  final Widget child;

  @override
  Widget build(BuildContext context) => Padding(
    padding: MediaQuery.viewInsetsOf(context),
    child: SafeArea(
      bottom: false,
      child: Stack(
        children: [
          Align(
            alignment: Alignment.bottomCenter,
            child: FractionallySizedBox(
              heightFactor: 0.94,
              alignment: Alignment.bottomCenter,
              child: Align(
                alignment: Alignment.bottomCenter,
                child: Material(
                  color: AppColor.raised,
                  borderRadius: const BorderRadius.vertical(
                    top: Radius.circular(AppRadius.sheet),
                  ),
                  clipBehavior: Clip.antiAlias,
                  child: child,
                ),
              ),
            ),
          ),
          const Positioned(
            left: AppSpace.m,
            right: AppSpace.m,
            top: AppSpace.xs,
            child: ToastPlace(),
          ),
        ],
      ),
    ),
  );
}

/// Shows the short line while there is one.
class ToastPlace extends ReadingWidget {
  const ToastPlace({this.isBelowWindows = false, super.key});

  /// An open window shows the line itself.
  final bool isBelowWindows;

  @override
  Widget build(BuildContext context, StateReader ref) {
    final toast = ref.watch(toastProvider);
    final isCovered =
        isBelowWindows && Navigator.of(context, rootNavigator: true).canPop();
    return toast == null || isCovered
        ? const SizedBox.shrink()
        : ToastBox(toast.text, sign: toast.about == null ? null : Icons.check);
  }
}

/// Asks before something is stored that cannot be changed later. [onYes] tells
/// if it worked. Gives null for "Go back", else that answer; with [failed] a
/// failure is told here and the window stays open.
Future<bool?> askFirst(
  BuildContext context, {
  required Widget title,
  required String yes,
  required String busy,
  required Future<bool> Function() onYes,
  List<String> texts = const [],
  String? failed,
}) => _open(
  context,
  _AskWindow(
    title: title,
    texts: texts,
    yes: yes,
    busy: busy,
    onYes: onYes,
    failed: failed,
  ),
);

class _AskWindow extends StatefulWidget {
  const _AskWindow({
    required this.title,
    required this.texts,
    required this.yes,
    required this.busy,
    required this.onYes,
    required this.failed,
  });

  final Widget title;
  final List<String> texts;
  final String yes;
  final String busy;
  final Future<bool> Function() onYes;
  final String? failed;

  @override
  State<_AskWindow> createState() => _AskWindowState();
}

class _AskWindowState extends State<_AskWindow> {
  bool _busy = false;
  bool _failed = false;

  Future<void> _go() async {
    setState(() {
      _busy = true;
      _failed = false;
    });
    final done = await widget.onYes();
    if (!mounted) return;
    if (done || widget.failed == null) {
      Navigator.pop(context, done);
    } else {
      setState(() {
        _busy = false;
        _failed = true;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return PopScope(
      canPop: !_busy,
      child: SafeArea(
        minimum: const EdgeInsets.all(AppSpace.m),
        child: Center(
          child: Semantics(
            scopesRoute: true,
            namesRoute: true,
            explicitChildNodes: true,
            child: Material(
              color: AppColor.surface,
              borderRadius: BorderRadius.circular(AppRadius.sheet),
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(18),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (_failed)
                      RedBox(
                        title: widget.failed!,
                        children: [
                          Text(
                            words.portfolioNothingChanged,
                            style: PortfolioText.help.copyWith(
                              color: AppColor.error,
                            ),
                          ),
                        ],
                      ),
                    Semantics(header: true, child: widget.title),
                    const SizedBox(height: AppSpace.s),
                    for (final text in [
                      ...widget.texts,
                      words.portfolioNoChangeLater,
                    ])
                      Text(text, style: PortfolioText.body),
                    const SizedBox(height: AppSpace.s),
                    WideButton(
                      _busy ? widget.busy : widget.yes,
                      onTap: _busy ? null : _go,
                    ),
                    const SizedBox(height: AppSpace.s),
                    LinkButton(
                      words.goBack,
                      onTap: _busy ? null : () => Navigator.pop(context),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
