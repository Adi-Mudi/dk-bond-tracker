import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/sheet_header.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/usecases/own_input.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/l10n/app_localizations.dart';

/// The line under a box the owner changed: what the websites say (FE-D-43).
class WebsiteLine extends StatelessWidget {
  const WebsiteLine(
    this.value, {
    required this.label,
    required this.onUse,
    super.key,
  });

  /// Null when no website told the fact.
  final String? value;
  final String label;
  final VoidCallback onUse;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    if (value == null) {
      return Padding(
        padding: const EdgeInsets.only(top: AppSpace.xs),
        child: Text(
          words.websiteNothing,
          style: AppText.caption.copyWith(color: AppColor.slate),
        ),
      );
    }
    return Row(
      spacing: AppSpace.xs,
      children: [
        Expanded(
          child: Text(
            words.youChanged(value!),
            style: AppText.caption.copyWith(color: AppColor.warning),
          ),
        ),
        TextButton(
          style: TextButton.styleFrom(
            foregroundColor: AppColor.accent,
            minimumSize: const Size.square(AppSize.touch),
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.s),
          ),
          onPressed: onUse,
          child: Text(
            words.useIt,
            semanticsLabel: words.useWebsite(label),
            style: AppText.caption.copyWith(fontWeight: FontWeight.w600),
          ),
        ),
      ],
    );
  }
}

/// A fact box that is open for typing. Enter or a tap beside it keeps the
/// value; closing the keyboard leaves the box as it was.
class OpenBox extends StatefulWidget {
  const OpenBox({
    required this.fact,
    required this.label,
    required this.start,
    required this.focus,
    required this.onKeep,
    required this.onLeave,
    required this.onWrong,
    required this.wrong,
    super.key,
  });

  final Fact fact;
  final String label;
  final String start;
  final FocusNode focus;
  final ValueChanged<Object?> onKeep;
  final VoidCallback onLeave;
  final ValueChanged<bool> onWrong;
  final bool wrong;

  @override
  State<OpenBox> createState() => _OpenBoxState();
}

class _OpenBoxState extends State<OpenBox> with WidgetsBindingObserver {
  late final _text = TextEditingController(text: widget.start)
    ..selection = TextSelection(
      baseOffset: 0,
      extentOffset: widget.start.length,
    );
  var _keyboardOpen = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance
      ..addObserver(this)
      ..addPostFrameCallback((_) {
        if (mounted) widget.focus.requestFocus();
      });
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _text.dispose();
    super.dispose();
  }

  @override
  void didChangeMetrics() {
    final open = View.of(context).viewInsets.bottom > 0;
    final closed = _keyboardOpen && !open;
    _keyboardOpen = open;
    if (closed && !widget.wrong) widget.onLeave();
  }

  void _keep({bool stay = false}) {
    final typed = readOwn(widget.fact, _text.text);
    if (typed.ok) return widget.onKeep(typed.value);
    widget.onWrong(true);
    if (stay) widget.focus.requestFocus();
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      ExcludeSemantics(child: FactLabel(widget.label)),
      const SizedBox(height: AppSpace.xs),
      AppTextField(
        controller: _text,
        focus: widget.focus,
        spokenName: widget.label,
        fill: AppColor.surface,
        wrong: widget.wrong,
        commas: widget.fact == Fact.faceValue,
        keyboard: switch (widget.fact) {
          Fact.company => TextInputType.text,
          Fact.creditDay => TextInputType.number,
          _ => const TextInputType.numberWithOptions(decimal: true),
        },
        action: TextInputAction.done,
        onChanged: () {
          if (widget.wrong && readOwn(widget.fact, _text.text).ok) {
            widget.onWrong(false);
          }
        },
        onSubmitted: () => _keep(stay: true),
        onTapOutside: _keep,
      ),
    ],
  );
}

/// A list of answers; gives back the chosen one or null.
Future<T?> showChoice<T extends Object>(
  BuildContext context, {
  required String title,
  required List<(T, String)> answers,
  T? current,
}) => showModalBottomSheet<T>(
  context: context,
  useRootNavigator: true,
  isScrollControlled: true,
  backgroundColor: AppColor.surface,
  constraints: BoxConstraints(
    maxHeight: MediaQuery.sizeOf(context).height * 0.8,
  ),
  shape: const RoundedRectangleBorder(
    borderRadius: BorderRadius.vertical(top: Radius.circular(AppRadius.sheet)),
  ),
  builder: (context) => SafeArea(
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const SizedBox(height: AppSpace.s),
        SheetHeader(title),
        Flexible(
          child: ListView(
            shrinkWrap: true,
            children: [
              for (final (value, name) in answers)
                ListTile(
                  minTileHeight: AppSize.touch,
                  selected: value == current,
                  title: Text(
                    name,
                    style: AppText.button.copyWith(
                      color: value == current ? AppColor.accent : AppColor.ink,
                    ),
                  ),
                  trailing: value == current
                      ? const Icon(
                          Icons.check,
                          size: AppSize.icon,
                          color: AppColor.accent,
                        )
                      : null,
                  onTap: () => Navigator.pop(context, value),
                ),
            ],
          ),
        ),
      ],
    ),
  ),
);

/// The calendar reports a tap on a year like a tap on a day; the list of years
/// still stands on the screen then.
bool _showsYears(BuildContext? calendar) {
  var found = false;
  void look(Element one) {
    found = found || one.widget is YearPicker;
    if (!found) one.visitChildren(look);
  }

  calendar?.visitChildElements(look);
  return found;
}

/// The calendar with "No end date" under it.
Future<OwnEnd?> showEndDate(BuildContext context, {DateTime? current}) {
  final calendar = GlobalKey();
  final first = DateTime(1990);
  final last = DateTime(2199, 12, 31);
  final start = current ?? DateTime.now();
  final shown = start.isBefore(first)
      ? first
      : start.isAfter(last)
      ? last
      : start;
  return showDialog<OwnEnd>(
    context: context,
    builder: (context) {
      final words = AppLocalizations.of(context);
      return Dialog(
        backgroundColor: AppColor.surface,
        insetPadding: const EdgeInsets.all(AppSpace.m),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.sheet),
        ),
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              SheetHeader(words.factMaturityDate),
              CalendarDatePicker(
                key: calendar,
                initialDate: shown,
                firstDate: first,
                lastDate: last,
                onDateChanged: (day) {
                  if (_showsYears(calendar.currentContext)) return;
                  Navigator.pop(context, (day: dayOnly(day)));
                },
              ),
              TextButton(
                style: TextButton.styleFrom(
                  foregroundColor: AppColor.accent,
                  minimumSize: const Size.square(AppSize.touch),
                ),
                onPressed: () => Navigator.pop(context, (day: null)),
                child: Text(words.noEndDate, style: AppText.button),
              ),
            ],
          ),
        ),
      );
    },
  );
}
