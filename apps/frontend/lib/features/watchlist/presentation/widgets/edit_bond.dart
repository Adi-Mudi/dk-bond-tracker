import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/state/edit_drafts.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';
import 'package:app/features/watchlist/presentation/state/save_bond.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/features/watchlist/presentation/widgets/add_bond_form.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/l10n/app_localizations.dart';

/// Edit target: the add form with the values of a saved bond. It has its own
/// state, so a half filled add form stays as it is.
class EditBond extends ConsumerWidget {
  const EditBond(this.id, {super.key});

  final String id;

  static bool _isEmpty(BondFacts site) =>
      site.company == null &&
      site.rating == null &&
      site.couponPercent == null &&
      site.maturityDate == null;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final loaded = ref.watch(savedBondProvider(id));
    final bond = loaded.value;
    if (loaded.hasError || bond == null) {
      final words = AppLocalizations.of(context);
      return loaded.hasError
          ? ProblemStrip(
              title: words.bondFailed,
              text: words.loadFailedHelp,
              onAgain: () => ref.invalidate(savedBondProvider(id)),
            )
          : const LoadingCards(count: 1);
    }
    return ProviderScope(
      overrides: [
        ownValuesProvider.overrideWith(
          () => OwnValuesController(
            OwnEdits(
              isin: bond.isin,
              own: ref.read(editDraftsProvider).own(id) ?? bond.own,
            ),
          ),
        ),
        isinLookupProvider.overrideWith(
          () => IsinLookupController(
            _isEmpty(bond.site)
                ? const LookupView(stage: LookupStage.notFound)
                : LookupView(stage: LookupStage.found, facts: bond.site),
          ),
        ),
        saveProvider.overrideWith(SaveController.new),
      ],
      child: _EditForm(bond),
    );
  }
}

class _EditForm extends ConsumerStatefulWidget {
  const _EditForm(this.bond);

  final SavedBond bond;

  @override
  ConsumerState<_EditForm> createState() => _EditFormState();
}

class _EditFormState extends ConsumerState<_EditForm> {
  late final SavedBond _bond = widget.bond;
  late final _isin = TextEditingController(text: _bond.isin);
  final _isinFocus = FocusNode();
  late final EditDrafts _drafts = ref.read(editDraftsProvider);
  late final EditDraft _draft = _drafts.of(_bond);
  var _isSaved = false;

  @override
  void dispose() {
    if (_isSaved || !_draft.changes(_bond)) _drafts.forget(_bond.id);
    _isinFocus.dispose();
    _isin.dispose();
    super.dispose();
  }

  void _saved(String id) {
    if (!mounted) return;
    _isSaved = true;
    ref.invalidate(savedBondProvider(_bond.id));
    ref.read(ledgerProvider.notifier).read().ignore();
    ref.read(watchlistPlaceProvider.notifier).details(_bond.id);
  }

  @override
  Widget build(BuildContext context) {
    ref.listen(
      ownValuesProvider.select((edits) => edits.own),
      (_, own) => _draft.own = own,
    );
    return AddBondForm(
      isin: _isin,
      isinFocus: _isinFocus,
      typed: _draft.typed,
      bond: _bond,
      onSaved: _saved,
      onCancel: ref.read(watchlistPlaceProvider.notifier).back,
    );
  }
}

/// The place of a form on the page: scrolls, and stays narrow on a tablet.
class FormPlace extends StatelessWidget {
  const FormPlace({required this.child, super.key});

  final Widget child;

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    padding: const EdgeInsets.fromLTRB(
      AppSpace.m,
      AppSpace.m,
      AppSpace.m,
      AppSize.fabBottom,
    ),
    child: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 600),
        child: child,
      ),
    ),
  );
}
