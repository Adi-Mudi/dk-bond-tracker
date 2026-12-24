import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';

import 'package:app/core/theme/app_theme.dart';

class FocusRing extends StatefulWidget {
  const FocusRing({required this.child, super.key});

  final Widget child;

  @override
  State<FocusRing> createState() => _FocusRingState();
}

class _FocusRingState extends State<FocusRing> {
  Rect? _around;
  bool _following = false;

  @override
  void initState() {
    super.initState();
    FocusManager.instance
      ..addListener(_refresh)
      ..addHighlightModeListener(_modeChanged);
    _refresh();
  }

  @override
  void dispose() {
    FocusManager.instance
      ..removeListener(_refresh)
      ..removeHighlightModeListener(_modeChanged);
    super.dispose();
  }

  void _modeChanged(FocusHighlightMode mode) => _refresh();

  void _refresh() {
    if (!_following) {
      _following = true;
      WidgetsBinding.instance.addPostFrameCallback(_follow);
    }
    WidgetsBinding.instance.scheduleFrame();
  }

  void _follow(Duration _) {
    if (!mounted) return;
    _following =
        FocusManager.instance.highlightMode == FocusHighlightMode.traditional;
    if (_following) WidgetsBinding.instance.addPostFrameCallback(_follow);
    final next = _selected();
    if (next != _around) setState(() => _around = next);
  }

  Rect? _selected() {
    final node = FocusManager.instance.primaryFocus;
    final place = node?.context;
    if (FocusManager.instance.highlightMode == FocusHighlightMode.touch ||
        node == null ||
        node is FocusScopeNode ||
        node.skipTraversal ||
        place == null ||
        !place.mounted ||
        place.findAncestorWidgetOfExactType<EditableText>() != null) {
      return null;
    }
    final box = place.findRenderObject();
    return box is RenderBox && box.attached && box.hasSize
        ? _visible(node.rect, box)
        : null;
  }

  static Rect? _visible(Rect control, RenderObject box) {
    var seen = control;
    for (RenderObject? at = box.parent; at != null; at = at.parent) {
      if (at is RenderAbstractViewport) {
        seen = seen.intersect(
          MatrixUtils.transformRect(at.getTransformTo(null), at.paintBounds),
        );
      }
    }
    return seen.width > 0 && seen.height > 0 ? seen : null;
  }

  @override
  Widget build(BuildContext context) => CustomPaint(
    foregroundPainter: _RingPainter(_around),
    child: widget.child,
  );
}

class _RingPainter extends CustomPainter {
  const _RingPainter(this.around);

  static const _width = 3.0;

  final Rect? around;

  @override
  void paint(Canvas canvas, Size size) {
    if (around case final rect?) {
      final screen = (Offset.zero & size).deflate(_width / 2);
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          rect.inflate(_width).intersect(screen),
          const Radius.circular(AppRadius.button),
        ),
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = _width
          ..color = AppColor.ink,
      );
    }
  }

  @override
  bool shouldRepaint(_RingPainter old) => old.around != around;
}
