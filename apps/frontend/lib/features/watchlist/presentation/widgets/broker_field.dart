import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/usecases/broker_names.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/owner_field.dart';
import 'package:app/l10n/app_localizations.dart';

class BrokerField extends StatelessWidget {
  const BrokerField(this.typed, {super.key});

  static const _roomForNames = 180.0;

  final TypedField typed;

  void _take(String name) {
    typed.text.value = TextEditingValue(
      text: name,
      selection: TextSelection.collapsed(offset: name.length),
    );
    typed.focus.unfocus();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: typed.changes,
    builder: (context, _) {
      final words = AppLocalizations.of(context);
      final wrong = brokerTooLong(typed.text.text);
      final names = typed.focus.hasFocus
          ? brokerSuggestions(typed.text.text)
          : const <String>[];
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OwnerField(
            typed,
            label: words.broker,
            hint: words.brokerHint,
            keyboard: TextInputType.text,
            wrong: wrong,
            roomBelow: _roomForNames,
          ),
          OwnerError(wrong ? words.brokerTooLong : null),
          if (names.isNotEmpty) _Names(names, onTake: _take),
        ],
      );
    },
  );
}

class _Names extends StatelessWidget {
  const _Names(this.names, {required this.onTake});

  final List<String> names;
  final ValueChanged<String> onTake;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.s),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: AppSpace.xs,
      children: [
        Wrap(
          spacing: AppSpace.s,
          runSpacing: AppSpace.s,
          children: [
            for (final name in names)
              OutlinedButton(
                onPressed: () => onTake(name),
                style: OutlinedButton.styleFrom(
                  minimumSize: const Size.square(AppSize.touch),
                  padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  backgroundColor: AppColor.canvas,
                  foregroundColor: AppColor.ink,
                  textStyle: AppText.button,
                  side: const BorderSide(color: AppColor.hairline),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(AppRadius.button),
                  ),
                ),
                child: Text(name),
              ),
          ],
        ),
        Text(
          AppLocalizations.of(context).brokerOther,
          style: AppText.micro.copyWith(color: AppColor.slate),
        ),
      ],
    ),
  );
}
