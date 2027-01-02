import 'package:flutter/material.dart';

/// While a window closes Flutter lets every tap through to the page under it.
/// The second of two quick taps must not reach it, so a layer under the window
/// catches it until the window is gone.
mixin _CatchesTaps<T> on ModalRoute<T> {
  @override
  Iterable<OverlayEntry> createOverlayEntries() => [
    OverlayEntry(builder: (_) => const AbsorbPointer(child: SizedBox.expand())),
    ...super.createOverlayEntries(),
  ];
}

class _Window<T> extends RawDialogRoute<T> with _CatchesTaps<T> {
  _Window({
    required super.pageBuilder,
    required super.barrierColor,
    required super.transitionDuration,
    required super.transitionBuilder,
  }) : super(barrierDismissible: false);
}

class _Question<T> extends DialogRoute<T> with _CatchesTaps<T> {
  _Question({
    required super.context,
    required super.builder,
    required super.barrierColor,
    required super.themes,
  }) : super(
         barrierDismissible: false,
         traversalEdgeBehavior: TraversalEdgeBehavior.closedLoop,
       );
}

class _Menu<T> extends ModalBottomSheetRoute<T> with _CatchesTaps<T> {
  _Menu({
    required super.builder,
    required super.capturedThemes,
    required super.barrierLabel,
    required super.barrierOnTapHint,
    required super.modalBarrierColor,
    required super.backgroundColor,
    required super.shape,
  }) : super(isScrollControlled: true);
}

/// The second of two quick taps finds the window of the first one open.
bool _isCovered(BuildContext context, NavigatorState root) {
  final page = ModalRoute.of(context);
  return page?.navigator == root ? !page!.isCurrent : root.canPop();
}

Future<T?> _open<T>(
  BuildContext context,
  ModalRoute<T> Function(NavigatorState root) route,
) async {
  final root = Navigator.of(context, rootNavigator: true);
  return _isCovered(context, root) ? null : await root.push(route(root));
}

/// Opens a window over the whole app. A tap beside it does not close it.
Future<T?> openWindow<T>(
  BuildContext context,
  Widget window, {
  required Color shade,
  required RouteTransitionsBuilder moving,
}) => _open(
  context,
  (_) => _Window<T>(
    pageBuilder: (context, _, _) => window,
    barrierColor: shade,
    transitionDuration: MediaQuery.disableAnimationsOf(context)
        ? Duration.zero
        : Durations.medium1,
    transitionBuilder: moving,
  ),
);

/// Opens a question in the middle. A tap beside it does not close it.
Future<T?> openQuestion<T>(
  BuildContext context,
  Widget question, {
  required Color shade,
}) => _open(
  context,
  (root) => _Question<T>(
    context: context,
    builder: (_) => question,
    barrierColor: shade,
    themes: InheritedTheme.capture(from: context, to: root.context),
  ),
);

/// Opens a menu from below. A tap beside it closes it.
Future<T?> openMenuSheet<T>(
  BuildContext context, {
  required WidgetBuilder builder,
  required Color color,
  required ShapeBorder shape,
}) => _open(context, (root) {
  final words = MaterialLocalizations.of(context);
  return _Menu<T>(
    builder: builder,
    capturedThemes: InheritedTheme.capture(from: context, to: root.context),
    barrierLabel: words.scrimLabel,
    barrierOnTapHint: words.scrimOnTapHint(words.bottomSheetLabel),
    modalBarrierColor: Theme.of(context).bottomSheetTheme.modalBarrierColor,
    backgroundColor: color,
    shape: shape,
  );
});

/// Closes the window [context] stands in, and nothing else: a second call finds
/// it closed, and a window or page above it stays.
void closeWindow(BuildContext context, [Object? answer]) {
  final window = ModalRoute.of(context);
  if (window == null || !window.isActive) return;
  window.isCurrent
      ? window.navigator!.pop(answer)
      : window.navigator!.removeRoute(window, answer);
}
