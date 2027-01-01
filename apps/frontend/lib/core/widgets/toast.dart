import 'dart:async';

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';

/// A short line that goes away by itself; [Toast.about] is what it speaks of,
/// [Toast.undo] takes back what was just done.
typedef Toast = ({String text, String? about, VoidCallback? undo});

class ToastController extends Store<Toast?> {
  static const time = Duration(seconds: 3);
  static const undoTime = Duration(seconds: 10);
  static const _afterHold = Duration(seconds: 1);

  Timer? _end;

  @override
  Toast? build() {
    ref.onDispose(() => _end?.cancel());
    return null;
  }

  void show(String text, {String? about, VoidCallback? undo}) {
    if (!ref.mounted) return;
    state = (text: text, about: about, undo: undo);
    _endAfter(undo == null ? time : undoTime);
  }

  void _endAfter(Duration wait) {
    _end?.cancel();
    _end = Timer(wait, () => state = null);
  }

  /// The line goes first, so a second tap finds nothing.
  void undo() {
    final undo = state?.undo;
    _end?.cancel();
    state = null;
    undo?.call();
  }

  /// A line with the keyboard or the mouse on its button stays.
  void hold(bool held) {
    if (state?.undo == null) return;
    held ? _end?.cancel() : _endAfter(_afterHold);
  }
}

final toastProvider = StoreProvider<ToastController, Toast?>(
  ToastController.new,
);

/// The dark line at the end of a page, with at most one button.
class ToastBox extends StatelessWidget {
  const ToastBox(
    this.text, {
    this.sign,
    this.action,
    this.onAct,
    this.onHold,
    super.key,
  });

  final String text;
  final IconData? sign;
  final String? action;
  final VoidCallback? onAct;

  /// True while the keyboard or the mouse is on the button.
  final ValueChanged<bool>? onHold;

  @override
  Widget build(BuildContext context) => Material(
    color: AppColor.ink,
    borderRadius: BorderRadius.circular(AppRadius.button),
    child: ConstrainedBox(
      constraints: const BoxConstraints(minHeight: AppSize.touch),
      child: Padding(
        padding: const EdgeInsetsDirectional.only(
          start: AppSpace.m,
          end: AppSpace.xs,
        ),
        child: Row(
          spacing: AppSpace.s,
          children: [
            if (sign case final sign?)
              Icon(sign, size: AppSize.iconSmall, color: AppColor.onAccent),
            Expanded(
              child: Semantics(
                liveRegion: true,
                child: Text(
                  text,
                  style: AppText.help.copyWith(color: AppColor.onAccent),
                ),
              ),
            ),
            if (action case final name?)
              TextButton(
                style: TextButton.styleFrom(
                  foregroundColor: AppColor.undo,
                  minimumSize: const Size.square(AppSize.touch),
                ),
                onPressed: onAct,
                onFocusChange: onHold,
                onHover: onHold,
                child: Text(
                  name,
                  style: AppText.button.copyWith(fontWeight: FontWeight.w600),
                ),
              ),
          ],
        ),
      ),
    ),
  );
}
