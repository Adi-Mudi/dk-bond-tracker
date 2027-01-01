import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/indian_commas.dart';
import 'package:app/features/watchlist/domain/usecases/move_checks.dart';
import 'package:app/features/watchlist/presentation/widgets/move_look.dart';
import 'package:app/l10n/app_localizations.dart';

/// The name over a box, what stands at its end, and the mistake below.
class MoveFrame extends StatelessWidget {
  const MoveFrame(
    this.name, {
    required this.child,
    this.beside,
    this.error,
    this.isNotice = false,
    super.key,
  });

  final String name;
  final String? beside;
  final Widget child;
  final String? error;

  /// Orange: a sign was not taken, and what stands in the box is right.
  final bool isNotice;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 9),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          spacing: AppSpace.s,
          children: [
            ExcludeSemantics(child: Text(name, style: moveHint)),
            if (beside case final beside?) Text(beside, style: moveHint),
          ],
        ),
        const SizedBox(height: 5),
        child,
        if (error case final error?)
          Padding(
            padding: const EdgeInsets.only(top: AppSpace.xs),
            child: Semantics(
              liveRegion: true,
              child: Text(
                error,
                style: AppText.caption.copyWith(
                  color: isNotice ? AppColor.warning : AppColor.error,
                ),
              ),
            ),
          ),
      ],
    ),
  );
}

/// An amount with the rupee sign. With a closed eye it shows dots until the
/// cursor is in the box.
class AmountBox extends StatelessWidget {
  const AmountBox({
    required this.name,
    required this.text,
    required this.focus,
    required this.hidden,
    this.hint,
    this.isWrong = false,
    this.isOn = true,
    this.formatters = const [],
    super.key,
  });

  /// Read aloud.
  final String name;
  final TextEditingController text;
  final FocusNode focus;
  final bool hidden;
  final String? hint;
  final bool isWrong;
  final bool isOn;
  final List<TextInputFormatter> formatters;

  static const _inset = 32.0;

  OutlineInputBorder _line(Color color, double width) => OutlineInputBorder(
    borderSide: BorderSide(color: color, width: width),
    borderRadius: BorderRadius.circular(AppRadius.button),
  );

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([text, focus]),
    builder: (context, _) {
      final words = AppLocalizations.of(context);
      final masked = hidden && !focus.hasFocus && text.text.isNotEmpty;
      final color = isWrong ? AppColor.error : AppColor.accent;
      return Semantics(
        label: name,
        textField: masked ? true : null,
        enabled: masked ? isOn : null,
        value: masked ? words.amountHidden : null,
        onTap: masked && isOn ? focus.requestFocus : null,
        validationResult: isWrong
            ? SemanticsValidationResult.invalid
            : SemanticsValidationResult.none,
        child: ExcludeSemantics(
          excluding: masked,
          child: Stack(
            fit: StackFit.passthrough,
            children: [
              TextField(
                controller: text,
                focusNode: focus,
                enabled: isOn,
                autocorrect: false,
                enableSuggestions: false,
                keyboardType: const TextInputType.numberWithOptions(
                  decimal: true,
                ),
                textInputAction: TextInputAction.done,
                inputFormatters: [...formatters, const IndianCommas()],
                scrollPadding: const EdgeInsets.all(AppSize.fabBottom),
                cursorColor: color,
                style: AppText.body.copyWith(
                  color: masked
                      ? Colors.transparent
                      : isOn
                      ? AppColor.ink
                      : AppColor.slate,
                ),
                decoration: InputDecoration(
                  filled: true,
                  fillColor: isOn ? AppColor.surface : AppColor.canvas,
                  hintText: hint,
                  hintStyle: AppText.body.copyWith(color: AppColor.slate),
                  constraints: const BoxConstraints(minHeight: AppSize.touch),
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 12,
                  ),
                  prefixIconConstraints: const BoxConstraints(),
                  prefixIcon: Padding(
                    padding: const EdgeInsetsDirectional.only(
                      start: 13,
                      end: 10,
                    ),
                    child: ExcludeSemantics(
                      child: Text(
                        '₹',
                        style: AppText.button.copyWith(color: AppColor.slate),
                      ),
                    ),
                  ),
                  enabledBorder: _line(color, isWrong ? 2 : 1),
                  disabledBorder: _line(AppColor.hairline, 1),
                  focusedBorder: _line(color, 2),
                ),
              ),
              if (masked)
                Positioned.fill(
                  left: _inset,
                  child: IgnorePointer(
                    child: Align(
                      alignment: AlignmentDirectional.centerStart,
                      child: Text(
                        words.amountDots,
                        style: AppText.body.copyWith(
                          color: isOn ? AppColor.ink : AppColor.slate,
                        ),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      );
    },
  );
}

/// The sign that leads above the maximum is not taken.
class NotAbove extends TextInputFormatter {
  const NotAbove(this.maximumMinor, {required this.onAbove});

  final int maximumMinor;
  final VoidCallback onAbove;

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) {
    if (!aboveMaximum(newValue.text.replaceAll(',', ''), maximumMinor)) {
      return newValue;
    }
    onAbove();
    return oldValue;
  }
}

/// Cuts what does not fit and tells it.
class CutAfter extends TextInputFormatter {
  const CutAfter(this.most, {required this.onCut});

  final int most;
  final void Function({required bool isCut}) onCut;

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) {
    final signs = newValue.text.runes;
    final isCut = signs.length > most;
    if (isCut || newValue.text != oldValue.text) onCut(isCut: isCut);
    if (!isCut) return newValue;
    final text = String.fromCharCodes(signs.take(most));
    return TextEditingValue(
      text: text,
      selection: TextSelection.collapsed(
        offset: newValue.selection.extentOffset.clamp(0, text.length),
      ),
    );
  }
}

/// A box that opens something: its text and the small arrow.
class OpenField extends StatelessWidget {
  const OpenField(
    this.text, {
    required this.name,
    required this.focus,
    required this.onTap,
    this.isWrong = false,
    super.key,
  });

  final String text;

  /// Read aloud before [text].
  final String name;
  final FocusNode? focus;
  final VoidCallback onTap;
  final bool isWrong;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    button: true,
    label: name,
    child: Material(
      color: AppColor.surface,
      shape: RoundedRectangleBorder(
        side: BorderSide(
          color: isWrong ? AppColor.error : AppColor.accent,
          width: isWrong ? 2 : 1,
        ),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        focusNode: focus,
        onTap: onTap,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: AppSize.touch),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            child: Row(
              children: [
                Expanded(child: Text(text, style: AppText.body)),
                const Icon(
                  Icons.arrow_drop_down,
                  size: AppSize.icon,
                  color: AppColor.accent,
                ),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}
