import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/settings/presentation/widgets/lock_parts.dart';

/// A window of the app lock, from below.
Future<T?> openLockSheet<T>(BuildContext context, Widget child) =>
    showModalBottomSheet<T>(
      context: context,
      useRootNavigator: true,
      isScrollControlled: true,
      backgroundColor: AppColor.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(AppRadius.sheet),
        ),
      ),
      builder: (context) => Padding(
        padding: MediaQuery.viewInsetsOf(context),
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(AppSpace.l),
            child: child,
          ),
        ),
      ),
    );

/// A second tap while the window closes must not close the page below it.
void closeLockSheet<T>(BuildContext context, [T? answer]) {
  if (ModalRoute.of(context)?.isCurrent ?? false) {
    Navigator.pop(context, answer);
  }
}

class LockSheetTitle extends StatelessWidget {
  const LockSheetTitle(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Semantics(
    header: true,
    child: Text(text, style: LockText.heading, textAlign: TextAlign.center),
  );
}
