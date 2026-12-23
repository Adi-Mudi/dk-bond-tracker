import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/domain/usecases/look_alikes.dart';
import 'package:app/l10n/app_localizations.dart';

class IsinHints extends StatelessWidget {
  const IsinHints({required this.hints, required this.onUse, super.key});

  final List<LookAlike> hints;
  final ValueChanged<String> onUse;

  @override
  Widget build(BuildContext context) => hints.isEmpty
      ? const SizedBox.shrink()
      : Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          spacing: AppSpace.s,
          children: [
            Semantics(
              liveRegion: true,
              child: Text(
                AppLocalizations.of(context).didYouMean,
                style: AppText.caption,
              ),
            ),
            for (final hint in hints)
              _Hint(hint, onUse: () => onUse(hint.isin)),
          ],
        );
}

class _Hint extends StatelessWidget {
  const _Hint(this.hint, {required this.onUse});

  final LookAlike hint;
  final VoidCallback onUse;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    String sign(String of) =>
        int.tryParse(of) == null ? words.signLetter(of) : words.signNumber(of);
    final at = hint.place - 1;
    return OutlinedButton(
      onPressed: onUse,
      style: OutlinedButton.styleFrom(
        minimumSize: const Size.fromHeight(AppSize.touch),
        padding: const EdgeInsets.all(AppSpace.s),
        alignment: AlignmentDirectional.centerStart,
        foregroundColor: AppColor.ink,
        side: const BorderSide(color: AppColor.accent),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text.rich(
            TextSpan(
              children: [
                TextSpan(text: hint.isin.substring(0, at)),
                TextSpan(
                  text: hint.meant,
                  style: const TextStyle(
                    color: AppColor.onAccent,
                    backgroundColor: AppColor.accent,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                TextSpan(text: hint.isin.substring(at + 1)),
              ],
            ),
            style: AppText.message.copyWith(fontFeatures: clearSigns),
          ),
          Text(
            words.hintPlace(hint.place, sign(hint.meant), sign(hint.typed)),
            style: AppText.caption.copyWith(
              color: AppColor.slate,
              fontFeatures: clearSigns,
            ),
          ),
        ],
      ),
    );
  }
}
