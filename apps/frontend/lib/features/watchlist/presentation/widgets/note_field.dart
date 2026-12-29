import 'package:flutter/material.dart';

import 'package:app/features/watchlist/domain/usecases/broker_names.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/owner_field.dart';
import 'package:app/l10n/app_localizations.dart';

class NoteField extends StatelessWidget {
  const NoteField(this.typed, {super.key});

  final TypedField typed;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: typed.changes,
    builder: (context, _) {
      final words = AppLocalizations.of(context);
      final wrong = noteTooLong(typed.text.text);
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OwnerField(
            typed,
            label: words.sourceNote,
            hint: words.sourceNoteHint,
            keyboard: TextInputType.text,
            wrong: wrong,
          ),
          OwnerError(wrong ? words.sourceNoteTooLong : null),
        ],
      );
    },
  );
}
