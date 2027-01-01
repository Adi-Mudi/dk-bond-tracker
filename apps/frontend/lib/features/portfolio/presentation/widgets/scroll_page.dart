import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/windows.dart';
import 'package:app/l10n/app_localizations.dart';

/// The moving part of a page, with the button back to its top and the short
/// line above the round button.
class ScrollPage extends StatefulWidget {
  const ScrollPage({
    required this.name,
    required this.children,
    this.controller,
    super.key,
  });

  /// Keeps the place of every page apart.
  final String name;
  final List<Widget> children;
  final ScrollController? controller;

  @override
  State<ScrollPage> createState() => _ScrollPageState();
}

class _ScrollPageState extends State<ScrollPage> {
  late final _own = ScrollController();
  bool _isDeep = false;

  ScrollController get _scroll => widget.controller ?? _own;

  @override
  void dispose() {
    _own.dispose();
    super.dispose();
  }

  bool _moved(ScrollMetrics at) {
    if (at.axis == Axis.vertical) {
      final deep = at.pixels > at.viewportDimension;
      if (deep != _isDeep) setState(() => _isDeep = deep);
    }
    return false;
  }

  void _up() => MediaQuery.disableAnimationsOf(context)
      ? _scroll.jumpTo(0)
      : _scroll
            .animateTo(0, duration: Durations.medium2, curve: Curves.easeOut)
            .ignore();

  @override
  Widget build(BuildContext context) => Stack(
    children: [
      NotificationListener<ScrollUpdateNotification>(
        onNotification: (moved) => _moved(moved.metrics),
        child: ListView(
          key: PageStorageKey('portfolio-${widget.name}'),
          controller: _scroll,
          padding: const EdgeInsets.only(top: AppSpace.m, bottom: 100),
          children: [
            for (final child in widget.children)
              Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: child is WidePart ? AppSpace.s : AppSpace.m,
                ),
                child: child,
              ),
          ],
        ),
      ),
      if (_isDeep)
        Positioned(
          left: 0,
          right: 0,
          bottom: AppSpace.l,
          child: Center(
            child: TextButton(
              style: TextButton.styleFrom(
                backgroundColor: AppColor.surface,
                foregroundColor: AppColor.ink,
                side: const BorderSide(color: AppColor.cardLine),
                shape: const StadiumBorder(),
                elevation: 3,
                minimumSize: const Size.square(AppSize.touch),
                padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                textStyle: PortfolioText.tag,
              ),
              onPressed: _up,
              child: Text('↑ ${AppLocalizations.of(context).top}'),
            ),
          ),
        ),
      const Positioned(
        left: AppSpace.m,
        right: AppSpace.m,
        bottom: AppSize.fabBottom + AppRadius.card,
        child: ToastPlace(isBelowWindows: true),
      ),
    ],
  );
}

/// A part of a [ScrollPage] that goes nearer to the edges of the screen.
class WidePart extends StatelessWidget {
  const WidePart({required this.child, super.key});

  final Widget child;

  @override
  Widget build(BuildContext context) => child;
}
