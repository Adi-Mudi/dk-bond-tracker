import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/marked_text_controller.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/state/typed_fields.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/features/watchlist/presentation/widgets/add_bond_form.dart';
import 'package:app/l10n/app_localizations.dart';

class WatchlistPage extends ConsumerStatefulWidget {
  const WatchlistPage({super.key});

  @override
  ConsumerState<WatchlistPage> createState() => _WatchlistPageState();
}

class _WatchlistPageState extends ConsumerState<WatchlistPage> {
  final _isin = MarkedTextController((text) {
    final slip = slipToShow(text);
    return slip == null ? null : (from: slip.from, to: slip.to);
  });

  final _isinFocus = FocusNode();
  final _typed = TypedFields();

  @override
  void dispose() {
    _typed.dispose();
    _isinFocus.dispose();
    _isin.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final view = ref.watch(watchlistViewProvider);
    ref.listen(isinLookupProvider.select((lookup) => lookup.facts?.isin), (
      _,
      isin,
    ) {
      if (isin != null) _typed.found(isin);
    });
    return Column(
      children: [
        if (view != WatchlistView.first)
          _Tabs(view, onSelect: ref.read(watchlistViewProvider.notifier).show),
        Expanded(
          child: view == WatchlistView.form
              ? SingleChildScrollView(
                  padding: const EdgeInsets.fromLTRB(
                    AppSpace.m,
                    AppSpace.m,
                    AppSpace.m,
                    AppSize.fabBottom,
                  ),
                  child: Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 600),
                      child: AddBondForm(
                        isin: _isin,
                        isinFocus: _isinFocus,
                        typed: _typed,
                      ),
                    ),
                  ),
                )
              : const _LedgerSoon(),
        ),
      ],
    );
  }
}

class _LedgerSoon extends StatelessWidget {
  const _LedgerSoon();

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(AppSpace.m),
        child: Column(
          spacing: AppSpace.s,
          children: [
            Text(
              words.comingSoon,
              style: AppText.navCodeStrong.copyWith(color: AppColor.slate),
            ),
            Text(
              words.ledgerSoon,
              style: AppText.message,
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}

class _Tabs extends StatelessWidget {
  const _Tabs(this.view, {required this.onSelect});

  final WatchlistView view;
  final ValueChanged<WatchlistView> onSelect;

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
            selected: view == WatchlistView.form,
            onTap: () => onSelect(WatchlistView.form),
          ),
          _Tab(
            words.tabLedger,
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
