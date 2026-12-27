import 'dart:async';

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/isin_company.dart';

/// A field the owner types: white with a green line, where a fetched fact is grey.
class OwnerField extends StatefulWidget {
  const OwnerField(
    this.typed, {
    required this.label,
    required this.hint,
    required this.keyboard,
    required this.wrong,
    this.action = TextInputAction.done,
    this.commas = false,
    this.masked = false,
    this.roomBelow = AppSize.fabBottom,
    super.key,
  });

  final TypedField typed;
  final String label;
  final String hint;
  final TextInputType keyboard;
  final bool wrong;
  final TextInputAction action;
  final bool commas;
  final bool masked;
  final double roomBelow;

  @override
  State<OwnerField> createState() => _OwnerFieldState();
}

/// The cursor goes when the keyboard on the screen goes, so that a hidden
/// amount hides again. A hardware keyboard takes no room: the cursor stays.
class _OwnerFieldState extends State<OwnerField> with WidgetsBindingObserver {
  /// Turning the phone closes the keyboard only for a moment.
  static const _turning = Duration(milliseconds: 500);

  var _keyboardOpen = false;
  Timer? _leaving;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    widget.typed.focus.addListener(_stay);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    widget.typed.focus.removeListener(_stay);
    _stay();
    super.dispose();
  }

  void _stay() => _leaving?.cancel();

  @override
  void didChangeMetrics() {
    final open = View.of(context).viewInsets.bottom > 0;
    final closed = _keyboardOpen && !open;
    _keyboardOpen = open;
    if (open) _stay();
    if (closed && widget.typed.focus.hasFocus) {
      _stay();
      _leaving = Timer(_turning, widget.typed.focus.unfocus);
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      ExcludeSemantics(child: FactLabel(widget.label)),
      const SizedBox(height: AppSpace.xs),
      AppTextField(
        controller: widget.typed.text,
        focus: widget.typed.focus,
        spokenName: widget.label,
        hint: widget.hint,
        fill: AppColor.surface,
        keyboard: widget.keyboard,
        action: widget.action,
        wrong: widget.wrong,
        commas: widget.commas,
        masked: widget.masked,
        roomBelow: widget.roomBelow,
        onTap: _stay,
      ),
    ],
  );
}

class OwnerError extends StatelessWidget {
  const OwnerError(this.message, {super.key});

  final String? message;

  @override
  Widget build(BuildContext context) => message == null
      ? const SizedBox.shrink()
      : IsinNote(message!, icon: Icons.error_outline, color: AppColor.error);
}
