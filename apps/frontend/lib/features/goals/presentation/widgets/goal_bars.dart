import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/goals/presentation/widgets/goal_parts.dart';
import 'package:app/l10n/app_localizations.dart';

const _under = Border(bottom: BorderSide(color: AppColor.hairline));

/// GOALS and FORM. The form itself has the bar with Back, so the first tab is
/// always the open one.
class GoalTabs extends StatelessWidget {
  const GoalTabs({
    required this.list,
    required this.form,
    required this.onForm,
    super.key,
  });

  final String list;
  final String form;
  final VoidCallback onForm;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(
      horizontal: AppSpace.m,
      vertical: AppSpace.xs,
    ),
    decoration: const BoxDecoration(color: AppColor.canvas, border: _under),
    child: Row(
      children: [
        _tab(list, chosen: true, onTap: () {}),
        _tab(form, chosen: false, onTap: onForm),
      ],
    ),
  );

  static Widget _tab(
    String text, {
    required bool chosen,
    required VoidCallback onTap,
  }) => Expanded(
    child: Semantics(
      button: true,
      selected: chosen,
      child: Material(
        color: chosen ? AppColor.accent : AppColor.canvas,
        borderRadius: BorderRadius.circular(AppRadius.button),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(AppRadius.button),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: AppSize.touch),
            child: Center(
              child: Text(
                text,
                textAlign: TextAlign.center,
                style: AppText.pill.copyWith(
                  fontWeight: FontWeight.w600,
                  color: chosen ? AppColor.onAccent : AppColor.slate,
                ),
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

/// Back, the name of the page, and the menu of a goal.
class GoalBackBar extends StatelessWidget {
  const GoalBackBar(this.title, {required this.onBack, this.onMenu, super.key});

  final String title;
  final VoidCallback onBack;
  final VoidCallback? onMenu;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: AppSpace.s, vertical: 6),
      decoration: const BoxDecoration(color: AppColor.raised, border: _under),
      child: Row(
        spacing: AppSpace.s,
        children: [
          _sign(words.back, Icons.arrow_back, onBack),
          Expanded(
            child: Semantics(
              header: true,
              // A very long name in large letters leaves room for the page.
              child: ConstrainedBox(
                constraints: BoxConstraints(
                  maxHeight: MediaQuery.sizeOf(context).height * 0.4,
                ),
                child: SingleChildScrollView(
                  primary: false,
                  child: Text(title, style: AppText.bar),
                ),
              ),
            ),
          ),
          if (onMenu case final open?)
            _sign(words.goalMore, Icons.more_vert, open),
        ],
      ),
    );
  }

  static Widget _sign(String name, IconData icon, VoidCallback onTap) =>
      IconButton(
        tooltip: name,
        onPressed: onTap,
        iconSize: AppSize.icon,
        color: AppColor.accent,
        padding: EdgeInsets.zero,
        constraints: const BoxConstraints.tightFor(
          width: AppSize.touch,
          height: AppSize.touch,
        ),
        icon: Icon(icon),
      );
}

/// The part under the bar. After one screen a button leads back to the top.
class GoalScroll extends StatefulWidget {
  const GoalScroll({
    required this.children,
    this.cards = const [],
    this.start = 0,
    this.onMoved,
    this.topButton = true,
    this.below = AppSize.fabBottom - AppSpace.xs,
    this.controller,
    super.key,
  });

  /// All of them are always there, so a form can jump to each of its boxes.
  final List<Widget> children;

  /// A long list under the [children]: only what is in sight is built.
  final List<Widget> cards;

  /// Where the page stands when it opens.
  final double start;
  final ValueChanged<double>? onMoved;
  final bool topButton;
  final double below;
  final ScrollController? controller;

  @override
  State<GoalScroll> createState() => _GoalScrollState();
}

class _GoalScrollState extends State<GoalScroll> {
  late final ScrollController _own = ScrollController(
    initialScrollOffset: widget.start,
  );
  static const _widest = 600.0;

  bool _far = false;

  ScrollController get _scroll => widget.controller ?? _own;

  @override
  void initState() {
    super.initState();
    _scroll.addListener(_look);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && _scroll.hasClients) _look();
    });
  }

  @override
  void dispose() {
    _scroll.removeListener(_look);
    _own.dispose();
    super.dispose();
  }

  void _look() {
    widget.onMoved?.call(_scroll.offset);
    final far = _scroll.offset > _scroll.position.viewportDimension;
    if (far != _far) setState(() => _far = far);
  }

  void _top() {
    if (MediaQuery.disableAnimationsOf(context)) return _scroll.jumpTo(0);
    _scroll
        .animateTo(0, duration: Durations.medium2, curve: Curves.easeOut)
        .ignore();
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return LayoutBuilder(
      builder: (context, room) => _page(
        words,
        side: math.max(AppSpace.m, (room.maxWidth - _widest) / 2),
      ),
    );
  }

  Widget _page(AppLocalizations words, {required double side}) {
    return Stack(
      alignment: Alignment.bottomCenter,
      children: [
        SizedBox.expand(
          child: CustomScrollView(
            controller: _scroll,
            slivers: [
              SliverPadding(
                padding: EdgeInsets.fromLTRB(side, AppSpace.m, side, 0),
                sliver: SliverToBoxAdapter(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: widget.children,
                  ),
                ),
              ),
              SliverPadding(
                padding: EdgeInsets.fromLTRB(side, 0, side, widget.below),
                sliver: SliverList.list(children: widget.cards),
              ),
            ],
          ),
        ),
        if (widget.topButton && _far)
          Padding(
            padding: const EdgeInsets.only(bottom: AppSpace.l),
            child: FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: AppColor.surface,
                foregroundColor: AppColor.ink,
                elevation: 2,
                side: BorderSide(color: greyLine),
                textStyle: AppText.caption.copyWith(
                  fontWeight: FontWeight.w600,
                ),
                padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
                shape: const StadiumBorder(),
              ),
              onPressed: _top,
              child: Text('↑ ${words.top}', semanticsLabel: words.backToTop),
            ),
          ),
      ],
    );
  }
}
