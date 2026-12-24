import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/marked_text_controller.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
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

  @override
  void dispose() {
    _isinFocus.dispose();
    _isin.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final form = ref.watch(addFormProvider);
    return Column(
      children: [
        _Tabs(form: form, onSelect: ref.read(addFormProvider.notifier).show),
        Expanded(
          child: form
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
                      child: AddBondForm(isin: _isin, isinFocus: _isinFocus),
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
  const _Tabs({required this.form, required this.onSelect});

  final bool form;
  final void Function({required bool form}) onSelect;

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
            selected: form,
            onTap: () => onSelect(form: true),
          ),
          _Tab(
            words.tabLedger,
            selected: !form,
            onTap: () => onSelect(form: false),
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
