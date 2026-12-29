import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/owner_field.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_window.dart';
import 'package:app/l10n/app_localizations.dart';

/// Asks for the ISIN and a hold of 2 seconds; true when the entry is gone.
Future<bool> showRemoveWindow(BuildContext context, SavedBond bond) async =>
    await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (context) => _RemoveWindow(bond),
    ) ??
    false;

class _RemoveWindow extends ConsumerStatefulWidget {
  const _RemoveWindow(this.bond);

  final SavedBond bond;

  @override
  ConsumerState<_RemoveWindow> createState() => _RemoveWindowState();
}

class _RemoveWindowState extends ConsumerState<_RemoveWindow> {
  static const _length = 12;

  final _isin = TextEditingController();
  final _focus = FocusNode();
  var _busy = false;
  var _failed = false;
  var _pasted = false;
  late final _typedOnly = TypedOnly(() => setState(() => _pasted = true));

  @override
  void dispose() {
    _focus.dispose();
    _isin.dispose();
    super.dispose();
  }

  Future<void> _remove() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _failed = false;
    });
    final gone = await ref
        .read(watchlistRepositoryProvider)
        .remove(widget.bond.id);
    if (!mounted) return;
    if (gone) return Navigator.pop(context, true);
    setState(() {
      _busy = false;
      _failed = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final bond = widget.bond;
    final typed = cleanIsin(_isin.text);
    final right = typed == bond.isin;
    final wrong = !right && typed.length >= _length;
    return PopScope(
      canPop: !_busy,
      child: Dialog(
        backgroundColor: AppColor.surface,
        insetPadding: const EdgeInsets.all(AppSpace.m),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.sheet),
        ),
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(AppSpace.m),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            spacing: 12,
            children: [
              Semantics(
                header: true,
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  spacing: AppSpace.s,
                  children: [
                    const Icon(
                      Icons.warning_amber_rounded,
                      color: AppColor.error,
                    ),
                    Expanded(
                      child: Text(
                        words.removeTitle,
                        style: AppText.heading.copyWith(color: AppColor.error),
                      ),
                    ),
                  ],
                ),
              ),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  switch (bond.own.company ?? bond.site.company) {
                    final name? => CompanyName(
                      name,
                      style: AppText.messageStrong,
                    ),
                    null => Text(
                      words.companyMissing,
                      style: AppText.messageStrong,
                    ),
                  },
                  IsinTag(bond.isin),
                  Text(
                    bond.input.broker ?? words.noBroker,
                    style: AppText.help.copyWith(color: AppColor.slate),
                  ),
                ],
              ),
              Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                spacing: AppSpace.xs,
                children: [
                  ExcludeSemantics(child: FactLabel(words.removeType)),
                  AppTextField(
                    controller: _isin,
                    focus: _focus,
                    spokenName: words.removeType,
                    fill: AppColor.surface,
                    capitals: true,
                    formatters: [_typedOnly],
                    wrong: wrong,
                    action: TextInputAction.done,
                    readOnly: _busy,
                    onChanged: () =>
                        setState(() => _pasted = _pasted && _isin.text.isEmpty),
                  ),
                  if (!right)
                    Text(
                      words.removeCount(typed.length),
                      style: AppText.caption,
                    ),
                  OwnerError(
                    wrong
                        ? words.removeWrong
                        : _pasted
                        ? words.removePasted
                        : null,
                  ),
                ],
              ),
              Text(
                words.removeNote,
                style: AppText.caption.copyWith(color: AppColor.slate),
              ),
              OwnerError(_failed ? words.removeFailed : null),
              if (right && !_busy)
                HoldButton(words.removeHold, onHeld: () => _remove().ignore())
              else
                FilledButton(
                  style: waitingStyle,
                  onPressed: null,
                  child: Text(words.remove),
                ),
              TextButton(
                style: TextButton.styleFrom(
                  foregroundColor: AppColor.accent,
                  minimumSize: const Size.square(AppSize.touch),
                ),
                onPressed: _busy ? null : () => Navigator.pop(context, false),
                child: Text(words.cancel, style: AppText.button),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Takes one new character at a time, so an ISIN is typed and not pasted.
class TypedOnly extends TextInputFormatter {
  const TypedOnly(this.onPaste);

  final VoidCallback onPaste;

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) {
    // The keyboard may still send small letters for what is shown in capitals.
    final before = oldValue.text.toUpperCase();
    final after = newValue.text.toUpperCase();
    final most = min(before.length, after.length);
    var start = 0;
    while (start < most && before[start] == after[start]) {
      start++;
    }
    var end = 0;
    while (end < most - start &&
        before[before.length - 1 - end] == after[after.length - 1 - end]) {
      end++;
    }
    if (after.length - start - end <= 1) return newValue;
    onPaste();
    return oldValue;
  }
}

/// Acts only after the finger stayed on it for 2 seconds.
class HoldButton extends StatefulWidget {
  const HoldButton(this.text, {required this.onHeld, super.key});

  static const time = Duration(seconds: 2);

  final String text;
  final VoidCallback onHeld;

  @override
  State<HoldButton> createState() => _HoldButtonState();
}

class _HoldButtonState extends State<HoldButton>
    with SingleTickerProviderStateMixin {
  /// The most one frame counts, so a frame that comes late never stands in
  /// for a finger that is already up.
  static const _longestFrame = Duration(milliseconds: 50);

  final _held = ValueNotifier(Duration.zero);
  late final Ticker _frames;
  late final AppLifecycleListener _life;
  var _last = Duration.zero;

  @override
  void initState() {
    super.initState();
    _frames = createTicker(_count);
    _life = AppLifecycleListener(onInactive: _release);
  }

  @override
  void dispose() {
    _life.dispose();
    _frames.dispose();
    _held.dispose();
    super.dispose();
  }

  void _press() {
    _release();
    _last = Duration.zero;
    _frames.start().ignore();
  }

  void _release() {
    _frames.stop();
    _held.value = Duration.zero;
  }

  /// Acts one frame after the time is full: a finger that went up before is
  /// known by then.
  void _count(Duration since) {
    if (_held.value >= HoldButton.time) {
      _frames.stop();
      return widget.onHeld();
    }
    final step = since - _last;
    _last = since;
    _held.value += step < _longestFrame ? step : _longestFrame;
  }

  /// A screen reader holds for the owner: double tap and hold.
  @override
  Widget build(BuildContext context) => Semantics(
    button: true,
    label: widget.text,
    onLongPress: _press,
    excludeSemantics: true,
    child: Listener(
      onPointerDown: (_) => _press(),
      onPointerUp: (_) => _release(),
      onPointerCancel: (_) => _release(),
      onPointerMove: (move) {
        if (!(Offset.zero & context.size!).contains(move.localPosition)) {
          _release();
        }
      },
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppRadius.button),
        child: AnimatedBuilder(
          animation: _held,
          builder: (context, text) => CustomPaint(
            painter: _Fill(
              _held.value.inMicroseconds / HoldButton.time.inMicroseconds,
            ),
            child: text,
          ),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: AppSize.touch),
            child: Center(
              child: Padding(
                padding: const EdgeInsets.all(AppSpace.s),
                child: Text(
                  widget.text,
                  textAlign: TextAlign.center,
                  style: AppText.button.copyWith(color: AppColor.onAccent),
                ),
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class _Fill extends CustomPainter {
  const _Fill(this.part);

  final double part;

  @override
  void paint(Canvas canvas, Size size) => canvas
    ..drawRect(Offset.zero & size, Paint()..color = AppColor.error)
    ..drawRect(
      Rect.fromLTWH(0, 0, size.width * part, size.height),
      Paint()..color = AppColor.ink.withValues(alpha: 0.35),
    );

  @override
  bool shouldRepaint(_Fill old) => old.part != part;
}
