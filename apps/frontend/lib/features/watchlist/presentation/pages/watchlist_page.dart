import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/marked_text_controller.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';
import 'package:app/features/watchlist/presentation/state/save_bond.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/features/watchlist/presentation/widgets/add_bond_form.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_details.dart';
import 'package:app/features/watchlist/presentation/widgets/edit_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_view.dart';
import 'package:app/features/watchlist/presentation/widgets/move_bond.dart';
import 'package:app/l10n/app_localizations.dart';

class WatchlistPage extends ReadingStatefulWidget {
  const WatchlistPage({
    required this.onMoved,
    required this.onGoals,
    super.key,
  });

  /// A bond was moved: the way to the Portfolio.
  final VoidCallback onMoved;

  /// The way to Goals, while a move waits.
  final VoidCallback onGoals;

  @override
  ReadingState<WatchlistPage> createState() => _WatchlistPageState();
}

class _WatchlistPageState extends ReadingState<WatchlistPage> {
  final _isin = MarkedTextController((text) {
    final slip = slipToShow(text);
    return slip == null ? null : (from: slip.from, to: slip.to);
  });

  final _isinFocus = FocusNode();
  final _typed = TypedFields();

  /// Back from Details finds the list where it was; every other way starts
  /// at the top.
  double _ledgerAt = 0;

  /// Undo ends when the app is left: Android may close it at any moment.
  late final AppLifecycleListener _app;

  @override
  void initState() {
    super.initState();
    _app = AppLifecycleListener(onHide: _endUndo);
  }

  /// Another item of the menu hides the page and stops its tickers.
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!TickerMode.valuesOf(context).enabled) {
      Future.microtask(_endUndo).ignore();
    }
  }

  void _endUndo() {
    if (mounted) ref.read(ledgerProvider.notifier).finishDismiss();
  }

  @override
  void dispose() {
    _app.dispose();
    _typed.dispose();
    _isinFocus.dispose();
    _isin.dispose();
    super.dispose();
  }

  /// A saved form starts empty the next time.
  void _empty() {
    _isin.clear();
    _typed.clear();
    ref.read(isinLookupProvider.notifier).cleared();
    ref.read(ownValuesProvider.notifier).clear();
    ref.read(saveProvider.notifier).reset();
  }

  void _saved(String id) {
    _empty();
    ref.read(ledgerProvider.notifier).read().ignore();
    ref.read(watchlistPlaceProvider.notifier).saved();
  }

  /// The list starts at its top the next time it is opened.
  void _moved() {
    _ledgerAt = 0;
    ref.read(watchlistPlaceProvider.notifier).show(WatchlistView.first);
    widget.onMoved();
  }

  /// The typed values stay for the next time (WL-H6).
  void _cancel() {
    ref.read(watchlistPlaceProvider.notifier).show(WatchlistView.first);
  }

  @override
  Widget build(BuildContext context) {
    final place = ref.watch(watchlistPlaceProvider);
    ref
      ..listen(isinLookupProvider.select((lookup) => lookup.facts?.isin), (
        _,
        isin,
      ) {
        if (isin != null) _typed.found(isin);
      })
      // The wait before Save ends when the form is left.
      ..listen(watchlistPlaceProvider.select((place) => place.view), (_, view) {
        if (view == WatchlistView.form) _ledgerAt = 0;
        if (view != WatchlistView.form) ref.read(saveProvider.notifier).leave();
        if (view != WatchlistView.ledger && view != WatchlistView.first) {
          _endUndo();
        }
      })
      // The answer of a Save may come while another tab is open.
      ..listen(saveProvider, (_, _) {});
    final tabs = switch (place.view) {
      WatchlistView.form || WatchlistView.ledger || WatchlistView.edit => true,
      WatchlistView.first ||
      WatchlistView.details ||
      WatchlistView.move => false,
    };
    final page = Column(
      children: [
        if (tabs)
          _Tabs(
            place.view,
            count: ref.watch(ledgerProvider.select((view) => view.watching)),
            onSelect: ref.read(watchlistPlaceProvider.notifier).show,
          ),
        Expanded(
          child: switch (place.view) {
            WatchlistView.first || WatchlistView.ledger => Ledger(
              start: _ledgerAt,
              onMoved: (at) => _ledgerAt = at,
            ),
            WatchlistView.form => FormPlace(
              child: AddBondForm(
                isin: _isin,
                isinFocus: _isinFocus,
                typed: _typed,
                onSaved: _saved,
                onCancel: _cancel,
              ),
            ),
            WatchlistView.details => BondDetails(place.bondId!),
            WatchlistView.edit => FormPlace(child: EditBond(place.bondId!)),
            WatchlistView.move => MoveBond(
              place.bondId!,
              onMoved: _moved,
              onGoals: widget.onGoals,
              onBack: ref.read(watchlistPlaceProvider.notifier).back,
            ),
          },
        ),
      ],
    );
    return Stack(
      children: [
        Positioned.fill(child: page),
        Positioned(
          left: AppSpace.m,
          right: AppSpace.m,
          // Above the round button, which only the ledger has.
          bottom: place.isLedger
              ? AppSize.fabBottom - AppSize.bar + 56 + AppSpace.s
              : AppSpace.m,
          child: const _Toasts(),
        ),
      ],
    );
  }
}

/// Undo of a dismissed alert, and the line after a copy.
class _Toasts extends ReadingWidget {
  const _Toasts();

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final toast = ref.watch(toastProvider);
    final undo = ref.watch(ledgerProvider.select((view) => view.undo));
    return Column(
      mainAxisSize: MainAxisSize.min,
      spacing: AppSpace.s,
      children: [
        if (toast != null) ToastBox(toast.text, sign: Icons.check),
        if (undo != null)
          ToastBox(
            words.alertDismissed,
            action: words.undo,
            onAct: ref.read(ledgerProvider.notifier).undoDismiss,
          ),
      ],
    );
  }
}

class _Tabs extends StatelessWidget {
  const _Tabs(this.view, {required this.count, required this.onSelect});

  final WatchlistView view;

  final int count;
  final ValueChanged<WatchlistView> onSelect;

  bool get _isForm => view != WatchlistView.ledger;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.m,
        vertical: AppSpace.xs,
      ),
      decoration: const BoxDecoration(
        color: AppColor.canvas,
        border: Border(bottom: BorderSide(color: AppColor.hairline)),
      ),
      child: Row(
        children: [
          _Tab(
            words.tabAddForm,
            selected: _isForm,
            // Edit target is this tab already; the add form keeps waiting.
            onTap: _isForm ? () {} : () => onSelect(WatchlistView.form),
          ),
          _Tab(
            count == 0 ? words.tabLedger : words.tabLedgerCount(count),
            selected: view == WatchlistView.ledger,
            onTap: () => onSelect(WatchlistView.ledger),
          ),
        ],
      ),
    );
  }
}

class _Tab extends StatelessWidget {
  const _Tab(this.text, {required this.selected, required this.onTap});

  final String text;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Expanded(
    child: Semantics(
      button: true,
      selected: selected,
      child: Material(
        color: selected ? AppColor.accent : AppColor.canvas,
        borderRadius: BorderRadius.circular(AppRadius.button),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(AppRadius.button),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: AppSize.touch),
            child: Center(
              child: Text(
                text,
                style: AppText.pill.copyWith(
                  fontWeight: FontWeight.w600,
                  color: selected ? AppColor.onAccent : AppColor.slate,
                ),
              ),
            ),
          ),
        ),
      ),
    ),
  );
}
