import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/isin_company.dart';

/// A field the owner types: white with a green line, where a fetched fact is grey.
class OwnerField extends StatelessWidget {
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
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      ExcludeSemantics(child: FactLabel(label)),
      const SizedBox(height: AppSpace.xs),
      AppTextField(
        controller: typed.text,
        focus: typed.focus,
        spokenName: label,
        hint: hint,
        fill: AppColor.surface,
        keyboard: keyboard,
        action: action,
        wrong: wrong,
        commas: commas,
        masked: masked,
        roomBelow: roomBelow,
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
