import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/watchlist/domain/usecases/payout_lines.dart';
import 'package:app/features/watchlist/presentation/state/move_draft.dart';
import 'package:app/features/watchlist/presentation/widgets/move_fields.dart';
import 'package:app/features/watchlist/presentation/widgets/move_look.dart';
import 'package:app/l10n/app_localizations.dart';

/// One old payout: the tick, the day with what it means, and the amount.
class OldPayoutRow extends StatefulWidget {
  const OldPayoutRow(
    this.draft,
    this.at, {
    required this.hidden,
    required this.onShown,
    required this.onGone,
    super.key,
  });

  final MoveDraft draft;
  final int at;
  final bool hidden;

  /// The cursor of the amount while the line is built.
  final ValueChanged<FocusNode> onShown;
  final VoidCallback onGone;

  @override
  State<OldPayoutRow> createState() => _OldPayoutRowState();
}

class _OldPayoutRowState extends State<OldPayoutRow> {
  static const _amountWidth = 138.0;

  PayoutLine get _line => widget.draft.lines[widget.at];

  late final _text = TextEditingController(text: _line.typed);
  final _focus = FocusNode();

  @override
  void initState() {
    super.initState();
    _text.addListener(_typed);
    widget.onShown(_focus);
  }

  @override
  void dispose() {
    widget.onGone();
    _focus.dispose();
    _text.dispose();
    super.dispose();
  }

  void _typed() {
    if (_text.text != _line.typed) _put(_line.having(typed: _text.text));
  }

  void _put(PayoutLine line) => widget.draft.put(widget.at, line);

  bool get _isMoving => widget.draft.stage == MoveStage.moving;

  void _tick() => _put(_line.ticked());

  ({String text, Color color, String? spoken}) _says(AppLocalizations words) {
    final hidden = widget.hidden;
    ({String text, Color color, String? spoken}) red(String text) =>
        (text: text, color: AppColor.error, spoken: null);
    switch (widget.draft.saysOf(_line)) {
      case SaysExpected():
        final isFirst = _line.plan.number == 1;
        return (
          text: isFirst ? words.moveAsExpectedFirst : words.moveAsExpected,
          color: AppColor.slate,
          spoken: null,
        );
      case SaysDifferent(:final moreMinor):
        final say = moreMinor > 0
            ? words.moveMoreExpected
            : words.moveLessExpected;
        return (
          text: say(amountWords(words, moreMinor.abs(), hidden: hidden)),
          color: AppColor.warning,
          spoken: hidden ? say(words.amountHidden) : null,
        );
      case SaysDue():
        return red(words.moveStaysDue);
      case SaysSellers():
        return (
          text: words.portfolioNotForMeButton,
          color: AppColor.slate,
          spoken: null,
        );
      case SaysEmpty():
        return red(words.moveEnterAmount);
      case SaysWrong(:final slip):
        return red(words.moneySlip(slip));
      case SaysCheck():
        return red(words.moveCheckAmount);
    }
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final line = _line;
    final day = plainDay(line.plan.on);
    final note = _says(words);
    final amount = AmountBox(
      name: words.moveAmountOf(day),
      text: _text,
      focus: _focus,
      hidden: widget.hidden,
      isOn: line.isOn && !_isMoving,
      isWrong: widget.draft.saysOf(line) is SaysNotReady,
    );
    final middle = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // The tick tells the day to a screen reader.
        GestureDetector(
          excludeFromSemantics: true,
          behavior: HitTestBehavior.opaque,
          onTap: _isMoving ? null : _tick,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                day,
                style: AppText.body.copyWith(fontWeight: FontWeight.w700),
              ),
              Semantics(
                liveRegion: _focus.hasFocus,
                child: Text(
                  note.text,
                  semanticsLabel: note.spoken,
                  style: AppText.caption.copyWith(color: note.color),
                ),
              ),
            ],
          ),
        ),
        if (line.canBeSellers)
          TextButton(
            style: TextButton.styleFrom(
              foregroundColor: AppColor.accent,
              minimumSize: const Size.square(AppSize.touch),
              padding: EdgeInsets.zero,
              alignment: AlignmentDirectional.centerStart,
              tapTargetSize: MaterialTapTargetSize.shrinkWrap,
            ),
            onPressed: _isMoving ? null : () => _put(line.sellers()),
            child: Text(
              line.isSellers ? words.undo : words.portfolioNotForMe,
              style: AppText.caption.copyWith(
                fontWeight: FontWeight.w500,
                decoration: TextDecoration.underline,
              ),
            ),
          ),
      ],
    );
    final isLarge = largeLetters(context);
    return Container(
      padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
      decoration: const BoxDecoration(
        border: Border(bottom: BorderSide(color: AppColor.hairline)),
      ),
      child: Row(
        crossAxisAlignment: isLarge
            ? CrossAxisAlignment.start
            : CrossAxisAlignment.center,
        spacing: 10,
        children: [
          _Tick(
            words.moveReceivedOn(day),
            isOn: line.isOn,
            onTap: _isMoving ? null : _tick,
          ),
          Expanded(
            child: isLarge
                ? Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    spacing: AppSpace.xs,
                    children: [middle, amount],
                  )
                : middle,
          ),
          if (!isLarge) SizedBox(width: _amountWidth, child: amount),
        ],
      ),
    );
  }
}

class _Tick extends StatelessWidget {
  const _Tick(this.name, {required this.isOn, required this.onTap});

  final String name;
  final bool isOn;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    label: name,
    checked: isOn,
    enabled: onTap != null,
    onTap: onTap,
    excludeSemantics: true,
    child: Material(
      color: isOn ? AppColor.accent : AppColor.surface,
      shape: RoundedRectangleBorder(
        side: BorderSide(
          color: isOn ? AppColor.accent : AppColor.cardLine,
          width: 2,
        ),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: SizedBox.square(
          dimension: AppSize.touch,
          child: isOn
              ? const Icon(Icons.check, color: AppColor.onAccent)
              : null,
        ),
      ),
    ),
  );
}
