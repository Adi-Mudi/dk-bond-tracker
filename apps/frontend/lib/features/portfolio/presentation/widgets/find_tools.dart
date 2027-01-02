import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/core/widgets/window_route.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/holding_filter.dart';
import 'package:app/features/portfolio/presentation/state/holding_view.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/features/portfolio/presentation/widgets/windows.dart';
import 'package:app/l10n/app_localizations.dart';

String _nameOf(AppLocalizations words, FilterPart part, FilterValue value) =>
    switch (value) {
      final BondState state => words.state(state),
      true => words.portfolioToEnter,
      false => words.portfolioNothingToEnter,
      final String name => name,
      _ => switch (part) {
        FilterPart.payout => words.cycle(value as PayoutCycle?),
        FilterPart.broker => words.portfolioNoBroker,
        FilterPart.goal => words.portfolioNoGoal,
        _ => words.unrated,
      },
    };

String _partOf(AppLocalizations words, FilterPart part) => switch (part) {
  FilterPart.state => words.portfolioFilterState,
  FilterPart.payment => words.portfolioFilterPayment,
  FilterPart.payout => words.portfolioFilterPayout,
  FilterPart.broker => words.portfolioFilterBroker,
  FilterPart.rating => words.factRating,
  FilterPart.goal => words.portfolioFilterGoal,
};

/// How many bonds are shown, and the signs for filter, search and sort.
class FindTools extends ReadingStatefulWidget {
  const FindTools({
    required this.shown,
    required this.all,
    required this.hasSort,
    required this.onFilter,
    super.key,
  });

  final int shown;
  final int all;
  final bool hasSort;
  final VoidCallback onFilter;

  @override
  ReadingState<FindTools> createState() => _FindToolsState();
}

class _FindToolsState extends ReadingState<FindTools> {
  final _typed = TextEditingController();
  final _focus = FocusNode();

  HoldingViewController get _view => ref.read(holdingViewProvider.notifier);

  @override
  void initState() {
    super.initState();
    _typed.text = ref.read(holdingViewProvider).query;
  }

  @override
  void dispose() {
    _typed.dispose();
    _focus.dispose();
    super.dispose();
  }

  void _toggleSearch() {
    _view.toggleSearch();
    if (ref.read(holdingViewProvider).isSearching) _focus.requestFocus();
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final view = ref.watch(holdingViewProvider);
    ref.listen(holdingViewProvider.select((view) => view.query), (_, query) {
      if (query != _typed.text) _typed.text = query;
    });
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Ends(
          Semantics(
            liveRegion: true,
            child: Text(
              words.portfolioShowing(widget.shown, widget.all),
              style: PortfolioText.hint,
            ),
          ),
          Row(
            mainAxisSize: MainAxisSize.min,
            spacing: AppSpace.s,
            children: [
              ToolButton(
                view.chosen == 0
                    ? words.portfolioFilter
                    : words.portfolioFilterOn(view.chosen),
                Icons.filter_list,
                onTap: widget.onFilter,
                isOn: view.chosen > 0,
                count: view.chosen,
              ),
              ToolButton(
                words.portfolioSearchPage,
                Icons.search,
                onTap: _toggleSearch,
                isOn: view.isSearching,
              ),
              if (widget.hasSort)
                ToolButton(
                  words.portfolioSort,
                  Icons.swap_vert,
                  onTap: () => ref
                      .read(toastProvider.notifier)
                      .show(words.portfolioSortSoon),
                ),
            ],
          ),
        ),
        const SizedBox(height: AppSpace.s),
        if (view.isSearching) ...[
          const SizedBox(height: 1),
          ExcludeSemantics(
            child: Text(words.portfolioSearchPage, style: PortfolioText.hint),
          ),
          const SizedBox(height: 5),
          AppTextField(
            controller: _typed,
            focus: _focus,
            spokenName: words.portfolioSearchPage,
            hint: words.portfolioSearchHint,
            fill: AppColor.surface,
            action: TextInputAction.search,
            onChanged: () => _view.search(_typed.text),
            onClear: _view.toggleSearch,
            clearName: words.portfolioCloseSearch,
          ),
          const SizedBox(height: 10),
        ],
        if (view.chosen > 0) ...[
          ChipRows([
            for (final MapEntry(key: part, :value) in view.filter.entries)
              for (final one in value)
                AnswerChip(
                  '${_nameOf(words, part, one)} ✕',
                  spoken: words.portfolioTakeAway(_nameOf(words, part, one)),
                  isOn: true,
                  onTap: () => _view.toggle(part, one),
                ),
            AnswerChip(words.portfolioClearAll, onTap: _view.clearFilter),
          ]),
          const SizedBox(height: 12),
        ],
      ],
    );
  }
}

/// Search, filter and chip leave no bond.
class NoneFound extends ReadingWidget {
  const NoneFound({super.key});

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final view = ref.watch(holdingViewProvider);
    final query = view.query.trim();
    return EmptyBox(
      title: query.isEmpty
          ? words.portfolioNoneFound
          : words.portfolioNoneFoundFor(query),
      text: switch ((query.isNotEmpty, view.chosen > 0)) {
        (true, true) => words.portfolioBothHide,
        (false, true) => words.portfolioFilterHides,
        (true, false) => words.portfolioCheckSpelling,
        (false, false) => words.portfolioNoneInState,
      },
      buttons: [
        WideButton(
          words.portfolioShowAll,
          isMain: false,
          onTap: ref.read(holdingViewProvider.notifier).showAll,
        ),
      ],
    );
  }
}

/// The filter window. [group] is the chip that also holds, on Holdings.
Future<void> openFilter(
  BuildContext context,
  List<HeldBond> bonds, {
  required HoldingGroup group,
}) => openLowSheet(context, _FilterSheet(bonds, group));

class _FilterSheet extends ReadingWidget {
  const _FilterSheet(this.bonds, this.group);

  final List<HeldBond> bonds;
  final HoldingGroup group;

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final view = ref.watch(holdingViewProvider);
    final change = ref.read(holdingViewProvider.notifier);
    final shown = bonds
        .where((bond) => inGroup(bond, group) && view.lets(bond))
        .length;
    return Semantics(
      scopesRoute: true,
      namesRoute: true,
      explicitChildNodes: true,
      label: words.portfolioFilter,
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(AppSpace.m, 14, AppSpace.m, 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SheetTitle(words.portfolioFilter),
            Text(words.portfolioFilterHelp, style: PortfolioText.hint),
            for (final part in FilterPart.values) ...[
              const SizedBox(height: 9),
              Semantics(
                header: true,
                child: Text(_partOf(words, part), style: PortfolioText.hint),
              ),
              const SizedBox(height: 5),
              _values(words, view, change, part),
            ],
            const SizedBox(height: 18),
            WideButton(
              words.portfolioShowBonds(shown, bonds.length),
              onTap: () => closeWindow(context),
            ),
            const SizedBox(height: AppSpace.s),
            LinkButton(words.portfolioClearAll, onTap: change.clearFilter),
          ],
        ),
      ),
    );
  }

  Widget _values(
    AppLocalizations words,
    HoldingView view,
    HoldingViewController change,
    FilterPart part,
  ) {
    final chosen = view.filter[part] ?? const {};
    final counts = countsOf(bonds, part);
    return ChipRows([
      for (final value in {...counts.keys, ...chosen})
        if (words.portfolioChip(_nameOf(words, part, value), counts[value] ?? 0)
            case final text)
          AnswerChip(
            chosen.contains(value) ? words.portfolioChosen(text) : text,
            spoken: text,
            isOn: chosen.contains(value),
            onTap: () => change.toggle(part, value),
          ),
    ]);
  }
}

/// The title of a sheet, with what stands under it, and the cross.
class SheetTitle extends StatelessWidget {
  const SheetTitle(this.title, {this.below = const [], super.key});

  final String title;
  final List<Widget> below;

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: below.isEmpty
                  ? const EdgeInsets.symmetric(vertical: 11)
                  : const EdgeInsets.only(bottom: 6),
              child: Semantics(
                header: true,
                child: Text(title, style: PortfolioText.heading),
              ),
            ),
            ...below,
          ],
        ),
      ),
      IconButton(
        tooltip: AppLocalizations.of(context).close,
        onPressed: () => closeWindow(context),
        constraints: const BoxConstraints.tightFor(
          width: AppSize.touch,
          height: AppSize.touch,
        ),
        icon: const Icon(
          Icons.close,
          size: AppSize.icon,
          color: AppColor.slate,
        ),
      ),
    ],
  );
}
