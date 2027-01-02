import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/later_button.dart';
import 'package:app/l10n/app_localizations.dart';

/// App icon and name. All gaps and sizes on these two pages are those of the locked screens.
class AppSign extends StatelessWidget {
  const AppSign({
    required this.shadow,
    this.spacing = -0.22,
    this.height = 1.3,
    super.key,
  });

  final BoxShadow shadow;

  /// Letter spacing and line height of the name; the three locked screens differ a little.
  final double spacing;
  final double height;

  @override
  Widget build(BuildContext context) => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      DecoratedBox(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(AppRadius.startIcon),
          boxShadow: [shadow],
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(AppRadius.startIcon),
          child: Image.asset(
            'assets/images/app-icon.png',
            width: AppSize.startIcon,
            height: AppSize.startIcon,
            excludeFromSemantics: true,
          ),
        ),
      ),
      const SizedBox(height: 20),
      Text(
        AppLocalizations.of(context).appName,
        style: AppText.brand.copyWith(height: height, letterSpacing: spacing),
        textAlign: TextAlign.center,
      ),
    ],
  );
}

/// Shown when the app cannot start (locked screens app-start/fault.html and
/// fault_report.html).
class FaultPage extends StatelessWidget {
  const FaultPage({required this.onRetry, this.storageFull = false, super.key});

  final VoidCallback onRetry;
  final bool storageFull;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Scaffold(
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, phone) => Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(AppSpace.l),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 300),
                child: _MiddleWithout(
                  room: phone.maxHeight - 2 * AppSpace.l,
                  children: [
                    AppSign(
                      shadow: BoxShadow(
                        color: AppColor.ink.withValues(alpha: 0.08),
                        offset: const Offset(0, 4),
                        blurRadius: 12,
                      ),
                    ),
                    const SizedBox(height: 14),
                    ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 280),
                      child: Text(
                        storageFull ? words.faultStorage : words.faultMessage,
                        style: AppText.message.copyWith(
                          color: AppColor.slate,
                          height: 1.5,
                        ),
                        textAlign: TextAlign.center,
                      ),
                    ),
                    const SizedBox(height: 28),
                    ConstrainedBox(
                      constraints: const BoxConstraints(minWidth: 180),
                      child: FilledButton(
                        onPressed: onRetry,
                        child: Text(
                          words.tryAgain,
                          style: AppText.messageStrong,
                        ),
                      ),
                    ),
                    const SizedBox(height: AppSpace.l),
                    Text(
                      words.faultHelp,
                      style: AppText.help.copyWith(
                        color: AppColor.slate,
                        height: 1.5,
                      ),
                      textAlign: TextAlign.center,
                    ),
                    Padding(
                      padding: const EdgeInsets.only(top: AppSpace.l),
                      child: LaterButton(
                        words.report,
                        alignment: WrapAlignment.center,
                      ),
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

/// A column that stands in the middle of its [room] as if its last child were
/// not there: Report moves nothing above it (FE-D-73).
class _MiddleWithout extends Column {
  const _MiddleWithout({required this.room, super.children});

  final double room;

  @override
  RenderFlex createRenderObject(BuildContext context) => _RenderMiddleWithout(
    room,
    textDirection: getEffectiveTextDirection(context),
  );

  @override
  void updateRenderObject(
    BuildContext context,
    covariant _RenderMiddleWithout renderObject,
  ) {
    super.updateRenderObject(context, renderObject);
    renderObject.room = room;
  }
}

class _RenderMiddleWithout extends RenderFlex {
  _RenderMiddleWithout(this._room, {super.textDirection})
    : super(direction: Axis.vertical);

  double _room;
  set room(double value) {
    if (value == _room) return;
    _room = value;
    markNeedsLayout();
  }

  @override
  void performLayout() {
    super.performLayout();
    final above = size.height - lastChild!.size.height;
    final top = math.max<double>(0, (_room - above) / 2);
    for (final child in getChildrenAsList()) {
      (child.parentData! as FlexParentData).offset += Offset(0, top);
    }
    size = Size(size.width, math.max(_room, size.height + top));
  }
}
