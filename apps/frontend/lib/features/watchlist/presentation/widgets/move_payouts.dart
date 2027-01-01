import 'package:flutter/material.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/features/watchlist/domain/usecases/payout_lines.dart';
import 'package:app/features/watchlist/presentation/state/move_draft.dart';
import 'package:app/features/watchlist/presentation/widgets/move_line.dart';
import 'package:app/features/watchlist/presentation/widgets/move_look.dart';
import 'package:app/features/watchlist/presentation/widgets/move_windows.dart';
import 'package:app/l10n/app_localizations.dart';

/// "Did you get these payouts?": every payout since the purchase, all ticked.
class OldPayoutList extends ReadingStatefulWidget {
  const OldPayoutList(this.draft, {super.key});

  final MoveDraft draft;

  @override
  ReadingState<OldPayoutList> createState() => _OldPayoutListState();
}

class _OldPayoutListState extends ReadingState<OldPayoutList> {
  final _scroll = ScrollController();

  /// The amounts on the screen; only the lines in sight are built.
  final _amounts = <int, FocusNode>{};

  MoveDraft get _draft => widget.draft;

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  /// A line that is not ready gets the cursor, and nothing is sent.
  bool _isReady() {
    final at = _draft.firstNotReady;
    if (at >= 0) _show(at).ignore();
    return at < 0;
  }

  Future<void> _show(int at) async {
    if (!_amounts.containsKey(at)) _scroll.jumpTo(0);
    await WidgetsBinding.instance.endOfFrame;
    while (mounted && !_amounts.containsKey(at)) {
      final place = _scroll.position;
      if (place.pixels >= place.maxScrollExtent) return;
      _scroll.jumpTo(
        (place.pixels + place.viewportDimension / 2).clamp(
          0,
          place.maxScrollExtent,
        ),
      );
      await WidgetsBinding.instance.endOfFrame;
    }
    if (mounted) _amounts[at]?.requestFocus();
  }

  String _button(AppLocalizations words) {
    final lines = _draft.lines;
    final ticks = lines.where((line) => line.isOn).length;
    return ticks > 0
        ? words.moveWithPayouts(ticks)
        : lines.every((line) => line.isSellers)
        ? words.moveToPortfolio
        : words.moveWithoutPayouts;
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final hidden = ref.watch(
      frameProvider.select((frame) => frame.amountsHidden),
    );
    return ListenableBuilder(
      listenable: _draft,
      builder: (context, _) => Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          ColoredBox(
            color: AppColor.accent,
            child: Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: AppSpace.m,
                vertical: 11,
              ),
              child: sentenceWith(
                words.movePayoutsBar,
                TextSpan(
                  text: _draft.facts.company ?? words.companyMissing,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                style: AppText.help.copyWith(color: AppColor.onAccent),
              ),
            ),
          ),
          Flexible(
            child: CustomScrollView(
              controller: _scroll,
              shrinkWrap: true,
              slivers: [
                _part(top: 14, _head(words)),
                SliverPadding(
                  padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
                  sliver: SliverList.builder(
                    itemCount: _draft.lines.length,
                    itemBuilder: (context, at) => OldPayoutRow(
                      _draft,
                      at,
                      key: ValueKey('line ${_draft.lines[at].plan.month}'),
                      hidden: hidden,
                      onShown: (focus) => _amounts[at] = focus,
                      onGone: () => _amounts.remove(at),
                    ),
                  ),
                ),
                _part(
                  bottom: 20 + MediaQuery.viewPaddingOf(context).bottom,
                  _end(words, hidden: hidden),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _part(Widget child, {double top = 0, double bottom = 0}) =>
      SliverPadding(
        padding: EdgeInsets.fromLTRB(AppSpace.m, top, AppSpace.m, bottom),
        sliver: SliverToBoxAdapter(child: child),
      );

  Widget _head(AppLocalizations words) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    spacing: AppSpace.xs,
    children: [
      Semantics(
        header: true,
        child: Text(
          words.movePayoutsTitle,
          style: AppText.heading.copyWith(fontWeight: FontWeight.w700),
        ),
      ),
      BondName(_draft.facts, size: NameSize.sheet),
      Text(
        words.movePayoutsSince(_draft.lines.length, plainDay(_draft.boughtOn!)),
        style: moveHint,
      ),
      Text(words.movePayoutsCompare, style: moveHint),
      MoveLink(
        _draft.hasTick ? words.moveTicksAway : words.moveTickAll,
        onTap: _isMoving ? null : () => _draft.tickAll(on: !_draft.hasTick),
      ),
    ],
  );

  bool get _isMoving => _draft.stage == MoveStage.moving;

  Widget _end(AppLocalizations words, {required bool hidden}) {
    final lines = _draft.lines;
    final sum = receivedMinor(lines);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.only(top: 12, bottom: AppSpace.xxs),
          child: Wrap(
            alignment: WrapAlignment.spaceBetween,
            spacing: AppSpace.s,
            children: [
              Text(
                words.moveReceivedCount(
                  lines.where((line) => line.isOn).length,
                  lines.length,
                ),
                style: AppText.body.copyWith(fontWeight: FontWeight.w600),
              ),
              Text(
                amountWords(words, sum, hidden: hidden),
                semanticsLabel: hidden ? words.amountHidden : null,
                style: AppText.body.copyWith(
                  color: AppColor.success,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
        ),
        if (_draft.goal case final goal?) LinkedGoal(goal),
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 5),
          child: Text(
            words.portfolioNoChangeLater,
            style: moveHint.copyWith(fontWeight: FontWeight.w700),
          ),
        ),
        MoveAnswer(_draft, yes: _button(words), isReady: _isReady),
      ],
    );
  }
}
