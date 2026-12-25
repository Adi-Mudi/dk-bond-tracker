import 'dart:async';

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/glass_color.dart';
import 'package:app/l10n/app_localizations.dart';

class GlassTitle extends StatefulWidget {
  const GlassTitle({this.danger = false, super.key});

  final bool danger;

  @override
  State<GlassTitle> createState() => _GlassTitleState();
}

class _GlassTitleState extends State<GlassTitle> {
  late final AppLifecycleListener _life;
  Timer? _timer;
  int _step = TitleMove.steps;
  int _round = 0;
  bool _seen = false;
  bool _away = false;

  @override
  void initState() {
    super.initState();
    _life = AppLifecycleListener(onShow: _back, onHide: _leave);
  }

  void _stop() => _timer?.cancel();

  void _leave() {
    _away = true;
    _stop();
  }

  void _back() {
    _away = false;
    _start();
  }

  void _start() {
    _round = 0;
    _play();
  }

  /// Few pictures a second and a long rest: every picture draws the whole screen and costs power.
  void _play() {
    _stop();
    final move = _seen && !_away && !MediaQuery.disableAnimationsOf(context);
    setState(() => _step = move ? 0 : TitleMove.steps);
    if (!move) return;
    _timer = Timer.periodic(TitleMove.picture, (timer) {
      setState(() => _step = TitleMove.stepAt(timer.tick));
      if (_step == TitleMove.steps) _rest();
    });
  }

  void _rest() {
    _stop();
    _timer = Timer(widget.danger ? TitleMove.dangerRest : TitleMove.rest, () {
      _round++;
      _play();
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final seen =
        TickerMode.valuesOf(context).enabled &&
        !MediaQuery.disableAnimationsOf(context);
    if (seen == _seen) return;
    _seen = seen;
    _start();
  }

  @override
  void didUpdateWidget(GlassTitle old) {
    super.didUpdateWidget(old);
    if (widget.danger != old.danger) _start();
  }

  @override
  void dispose() {
    _stop();
    _life.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final move = TitleMove(_step / TitleMove.steps);
    final red = !widget.danger
        ? 0.0
        : MediaQuery.disableAnimationsOf(context)
        ? 1.0
        : _round.isEven
        ? move.colour
        : 1 - move.colour;
    return Semantics(
      label: widget.danger ? words.appNameDanger : words.appName,
      excludeSemantics: true,
      child: _Glass(words: words, move: move, red: red),
    );
  }
}

/// One round of the name: letters close from the last, open from the first, then all stands still.
class TitleMove {
  const TitleMove(this.value);

  static const moving = Duration(milliseconds: 2800);
  static const steps = 40;
  static const picture = Duration(milliseconds: 70);
  static const rest = Duration(milliseconds: 27200);
  static const dangerRest = Duration(milliseconds: 2400);

  /// A busy phone skips ticks, so the last step is also reached by any later tick.
  static int stepAt(int tick) => tick < steps ? tick : steps;

  static const _curve = Cubic(0.35, 0, 0.2, 1);

  final double value;

  double _part(int start, int length) => _curve.transform(
    ((value * moving.inMilliseconds - start) / length).clamp(0, 1),
  );

  double letter(int place, int count) {
    final closed = _part(300 + (count - 1 - place) * 60, 200);
    final born = _part(1750 + place * 90, 240);
    return 1 - closed + born;
  }

  double get gap => 1 - _part(800, 250) + _part(1750, 200);
  double get sign => 1 + 0.14 * (_part(1050, 250) - _part(1300, 300));
  double get colour => _part(1150, 400);
}

class _Glass extends StatelessWidget {
  const _Glass({required this.words, required this.move, required this.red});

  final AppLocalizations words;
  final TitleMove move;
  final double red;

  Widget _name(TitleMove move) {
    final letters = words.appNameRest.characters.toList();
    final style = AppText.bar.copyWith(color: GlassColor(red).letter);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Transform.scale(
          scale: move.sign,
          child: CircleAvatar(
            radius: AppSize.avatar / 2,
            backgroundColor: GlassColor(red).sign,
            foregroundColor: GlassColor(red).signText,
            child: Text(words.appNameSign, style: AppText.navActive),
          ),
        ),
        SizedBox(width: (AppSpace.s - AppSpace.xxs) * move.gap),
        for (final (i, letter) in letters.indexed)
          _Letter(letter, move.letter(i, letters.length), style),
      ],
    );
  }

  @override
  Widget build(BuildContext context) => Stack(
    alignment: Alignment.center,
    children: [
      Positioned.fill(child: RepaintBoundary(child: _Back(red))),
      Padding(
        padding: const EdgeInsets.fromLTRB(
          AppSpace.xs,
          AppSpace.xs,
          AppSpace.s + AppSpace.xxs,
          AppSpace.xs,
        ),
        child: RepaintBoundary(
          child: Stack(
            alignment: Alignment.center,
            children: [
              // Keeps the full size of the glass while the letters are closed.
              Opacity(opacity: 0, child: _name(const TitleMove(1))),
              _name(move),
            ],
          ),
        ),
      ),
    ],
  );
}

class _Back extends StatelessWidget {
  const _Back(this.red);

  final double red;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: ShapeDecoration(
      gradient: LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        stops: const [0, 0.48, 0.52, 1],
        colors: GlassColor(red).glass,
      ),
      shape: StadiumBorder(side: BorderSide(color: GlassColor(red).edge)),
      shadows: [
        BoxShadow(
          color: GlassColor(red).glow,
          blurRadius: AppSpace.s,
          spreadRadius: AppSpace.xxs * red,
          offset: Offset(0, AppSpace.xxs * (1 - red)),
        ),
      ],
    ),
  );
}

class _Letter extends StatelessWidget {
  const _Letter(this.letter, this.open, this.style);

  final String letter;
  final double open;
  final TextStyle style;

  @override
  Widget build(BuildContext context) => ClipRect(
    child: Align(
      alignment: Alignment.centerLeft,
      widthFactor: open,
      child: Text(
        letter,
        style: style.copyWith(color: style.color!.withValues(alpha: open)),
      ),
    ),
  );
}
