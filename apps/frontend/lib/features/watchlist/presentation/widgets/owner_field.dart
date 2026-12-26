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
  var _keyboardOpen = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeMetrics() {
    final open = View.of(context).viewInsets.bottom > 0;
    if (_keyboardOpen && !open) widget.typed.focus.unfocus();
    _keyboardOpen = open;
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
