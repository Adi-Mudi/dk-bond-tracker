import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';

/// A short line that goes away by itself; [Toast.about] is what it speaks of.
typedef Toast = ({String text, String? about});

class ToastController extends Notifier<Toast?> {
  static const time = Duration(seconds: 3);

  Timer? _end;

  @override
  Toast? build() {
    ref.onDispose(() => _end?.cancel());
    return null;
  }

  void show(String text, {String? about}) {
    if (!ref.mounted) return;
    _end?.cancel();
    state = (text: text, about: about);
    _end = Timer(time, () => state = null);
  }
}

final toastProvider = NotifierProvider<ToastController, Toast?>(
  ToastController.new,
);

/// The dark line at the end of a page, with at most one button.
class ToastBox extends StatelessWidget {
  const ToastBox(this.text, {this.sign, this.action, this.onAct, super.key});

  final String text;
  final IconData? sign;
  final String? action;
  final VoidCallback? onAct;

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
