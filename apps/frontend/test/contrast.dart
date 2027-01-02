// Measures the contrast of every painted text and sign. The rule of Flutter
// (textContrastGuideline) passes over a text that is joined with others into
// one name for the screen reader, for example a whole card.
import 'dart:ui' as ui;

import 'package:app/core/widgets/glass_title.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

/// WCAG 2.2: 4.5 to 1 for a text, 3 to 1 for a sign.
const _text = 4.5;
const _sign = 3.0;

/// The texts of the open page or window that are too pale, as
/// '"text" 3.91: colour on colour'. With the letters of
/// the app (loadFonts): the letters of a test are solid boxes.
/// The glass letters of the title have their own test (FEAT-001 TC-11).
Future<List<String>> tooPale(WidgetTester tester) async {
  final root = tester.binding.renderViews.first;
  final layer = root.debugLayer! as OffsetLayer;
  final (pixels, width, height) = (await tester.binding.runAsync(() async {
    final image = await layer.toImage(
      root.paintBounds,
      pixelRatio: 1 / tester.view.devicePixelRatio,
    );
    final bytes = await image.toByteData(
      format: ui.ImageByteFormat.rawStraightRgba,
    );
    final size = (bytes!, image.width, image.height);
    image.dispose();
    return size;
  }))!;

  // The colour of most pixels: letters are thin. A sign can be solid, so there
  // only the line around it counts.
  Color under(Rect box, {required bool isSign}) {
    final seen = <int, int>{};
    for (var y = box.top.floor() - 1; y <= box.bottom; y++) {
      for (var x = box.left.floor() - 1; x <= box.right; x++) {
        if (x < 0 || y < 0 || x >= width || y >= height) continue;
        if (isSign && box.contains(Offset(x + 0.5, y + 0.5))) continue;
        final pixel = pixels.getUint32((y * width + x) * 4);
        seen.update(pixel, (count) => count + 1, ifAbsent: () => 1);
      }
    }
    final rgba = seen.entries.reduce((a, b) => b.value > a.value ? b : a).key;
    return Color((rgba >> 8) | ((rgba & 0xFF) << 24));
  }

  final wrong = <String>{};
  void check(Element element, String text, TextStyle style) {
    final color = style.color;
    if (text.trim().isEmpty || color == null || color.a == 0) return;
    final box = element.renderObject! as RenderBox;
    final rect = _seen(box)
        .intersect(Offset.zero & Size(width.toDouble(), height.toDouble()));
    if (rect.width < 1 || rect.height < 1) return;
    final isSign = style.fontFamily == 'MaterialIcons';
    final back = under(rect, isSign: isSign);
    final lights = [
      Color.alphaBlend(color, back).computeLuminance() + 0.05,
      back.computeLuminance() + 0.05,
    ]..sort();
    final ratio = lights.last / lights.first;
    final least = isSign ? _sign : _text;
    if (ratio < least - 0.01) {
      String name(Color one) => one.toARGB32().toRadixString(16);
      wrong.add(
        '"$text" ${ratio.toStringAsFixed(2)}: ${name(color)} on ${name(back)}',
      );
    }
  }

  for (final element in find.byType(RichText).evaluate()) {
    if (!_isOpen(element) || _isTitle(element)) continue;
    final span = (element.widget as RichText).text;
    void walk(InlineSpan one, TextStyle above) {
      if (one is! TextSpan) return;
      final style = above.merge(one.style);
      if (one.text case final text?) check(element, text, style);
      for (final child in one.children ?? const <InlineSpan>[]) {
        walk(child, style);
      }
    }

    walk(span, const TextStyle());
  }
  for (final element in find.byType(EditableText).evaluate()) {
    final box = element.widget as EditableText;
    if (_isOpen(element)) check(element, box.controller.text, box.style);
  }
  return wrong.toList();
}

/// The part of the box that no scrolling page cuts off.
Rect _seen(RenderBox box) {
  var rect = box.localToGlobal(Offset.zero) & box.size;
  RenderObject child = box;
  for (var up = box.parent; up != null; up = up.parent) {
    if (up.describeApproximatePaintClip(child) case final clip?) {
      rect = rect.intersect(
        MatrixUtils.transformRect(up.getTransformTo(null), clip),
      );
    }
    child = up;
  }
  return rect;
}

bool _isTitle(Element element) =>
    element.findAncestorWidgetOfExactType<GlassTitle>() != null;

/// Not behind an open window.
bool _isOpen(Element element) => ModalRoute.of(element)?.isCurrent ?? true;
