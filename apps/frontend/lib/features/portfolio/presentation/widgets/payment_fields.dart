import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';
import 'package:app/features/portfolio/presentation/state/payment_draft.dart';
import 'package:app/features/portfolio/presentation/widgets/breakdown.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/pay_fields.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_check.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_words.dart';
import 'package:app/features/portfolio/presentation/widgets/tds_switch.dart';
import 'package:app/l10n/app_localizations.dart';

/// The fields of a payment, or of an early exit.
class PaymentFields extends StatelessWidget {
  const PaymentFields(
    this.check, {
    required this.split,
    required this.money,
    required this.places,
    required this.focus,
    required this.errorOf,
    required this.onChanged,
    super.key,
  });

  final PaymentCheck check;

  /// Null while there is no proper amount.
  final PaymentSplit? split;
  final Money money;

  /// Where each field stands, to go to it.
  final Map<PayField, GlobalKey> places;
  final Map<PayField, FocusNode> focus;
  final String? Function(PayField) errorOf;
  final ValueChanged<PaymentDraft> onChanged;

  AppLocalizations get _words => check.words;
  PaymentDraft get _draft => check.draft;
  PaymentMonth get _month => check.month;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: _draft.isExit
        ? _exitFields()
        : _paymentFields(_month.planned?.number == 1),
  );

  Widget _frame(
    PayField field,
    Widget child, {
    Widget? beside,
    String? error,
  }) => KeyedSubtree(
    key: places[field],
    child: FieldFrame(
      check.nameOf(field),
      beside: beside,
      error: error ?? errorOf(field),
      child: child,
    ),
  );

  Widget _amount(
    PayField field,
    String text,
    String hint,
    PaymentDraft Function(String) next,
  ) => _frame(
    field,
    TypeField.amount(
      name: check.nameOf(field),
      text: text,
      hint: hint,
      focus: focus[field]!,
      isHidden: money.isHidden,
      isWrong: errorOf(field) != null,
      onChanged: (text) => onChanged(next(text)),
    ),
  );

  Widget _day(
    PayField field,
    DateTime? day,
    PaymentDraft Function(DateTime) next, {
    Widget? beside,
  }) => _frame(
    field,
    DayField(
      name: check.nameOf(field),
      day: day,
      first: _month.purchasedOn,
      today: check.today,
      focus: focus[field]!,
      isWrong: errorOf(field) != null,
      onChosen: (day) => onChanged(next(day)),
    ),
    beside: beside,
  );

  Widget _answers<T>(
    PayField field,
    Map<T, String> answers,
    T? chosen,
    PaymentDraft Function(T) next,
  ) => _frame(
    field,
    Focus(
      focusNode: focus[field],
      skipTraversal: true,
      child: ChipRows([
        for (final MapEntry(key: value, value: name) in answers.entries)
          AnswerChip(
            value == chosen ? _words.portfolioChosen(name) : name,
            spoken: name,
            isOn: value == chosen,
            onTap: () => onChanged(next(value)),
          ),
      ]),
    ),
  );

  Widget _type() {
    final own = _draft.isOwnChoice;
    final minor = _draft.amountMinor;
    final pill = own
        ? Pill(_words.portfolioYourChoice, Tone.grey)
        : minor == null
        ? null
        : matchType(minor, _month).matched
        ? Pill(_words.portfolioMatched, Tone.green)
        : Pill(_words.portfolioNoMatch, Tone.amber);
    String nameOf(PaymentType type) => switch (plannedFor(type, _month)) {
      final minor? when minor > 0 => _words.portfolioTypeAmount(
        _words.paymentType(type),
        money(minor),
      ),
      _ => _words.paymentType(type),
    };
    return KeyedSubtree(
      key: places[PayField.type],
      child: FieldFrame(
        _words.portfolioPaymentType,
        beside: pill,
        error: errorOf(PayField.type),
        child: ChoiceBox(
          name: _words.portfolioPaymentType,
          focus: focus[PayField.type],
          isWrong: errorOf(PayField.type) != null,
          text: nameOf(_draft.type),
          chosen: _draft.type,
          choices: [
            for (final type in offeredTypes(minor, _month))
              (type, nameOf(type)),
          ],
          onChosen: (type) => onChanged(_draft.withType(type)),
        ),
      ),
    );
  }

  List<Widget> _exitFields() => [
    _type(),
    _day(PayField.exitOn, _draft.exitOn, (day) => _draft.copyWith(exitOn: day)),
    _amount(
      PayField.proceeds,
      _draft.proceeds,
      _words.portfolioProceedsHint,
      (text) => _draft.copyWith(proceeds: text),
    ),
    _answers(
      PayField.reason,
      {for (final one in ExitReason.values) one: _words.exitReason(one)},
      _draft.exitReason,
      (reason) => _draft.copyWith(exitReason: reason),
    ),
    KeyedSubtree(
      key: places[PayField.exitRemark],
      child: LongField(
        check.nameOf(PayField.exitRemark),
        _draft.exitRemark,
        focus[PayField.exitRemark]!,
        (text) => onChanged(_draft.copyWith(exitRemark: text)),
        hint: _words.portfolioExitRemarkHint,
        error: errorOf(PayField.exitRemark),
      ),
    ),
    const SizedBox(height: 5),
    Text(_words.portfolioExitHelp, style: PortfolioText.hint),
  ];

  List<Widget> _paymentFields(bool first) => [
    _amount(
      PayField.amount,
      _draft.amount,
      _words.portfolioAmountHint,
      (text) => _draft.withAmount(text, _month),
    ),
    const SizedBox(height: AppSpace.s),
    if (_month.planned case final planned?) _suggestions(planned),
    const SizedBox(height: 5),
    Text(
      [
        _words.portfolioSuggestHelp,
        if (first) _words.portfolioFirstSmaller,
      ].join(' '),
      style: PortfolioText.hint,
    ),
    const SizedBox(height: 12),
    Ends(
      Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(_words.portfolioTds, style: PortfolioText.body),
          Text(_words.portfolioTdsHelp, style: PortfolioText.hint),
        ],
      ),
      TdsSwitch(
        isOn: _draft.tds,
        onChanged: (on) => onChanged(_draft.withTds(on: on)),
      ),
    ),
    _type(),
    const SizedBox(height: 12),
    Breakdown(
      _month,
      split,
      type: _draft.type,
      isTyped: _draft.amount.trim().isNotEmpty,
      money: money,
    ),
    _day(
      PayField.creditedOn,
      _draft.creditedOn,
      (day) => _draft.copyWith(creditedOn: day),
      beside: _whenPlanned(),
    ),
    _answers(
      PayField.remark,
      {for (final one in Remark.values) one: _words.remark(one)},
      _draft.remark,
      (remark) => _draft.copyWith(remark: remark),
    ),
  ];

  Widget _suggestions(PlannedPayout planned) {
    Widget chip(String Function(String) text, int minor) => AnswerChip(
      text(money(minor)),
      onTap: () => onChanged(
        _draft
            .copyWith(isOwnChoice: false)
            .withAmount(typedRupees(minor), _month),
      ),
    );
    return ChipRows([
      chip(_words.portfolioSuggestNet, planned.expectedMinor),
      chip(
        _words.portfolioSuggestGross,
        planned.grossMinor + planned.principalMinor,
      ),
    ]);
  }

  /// How far the chosen day is from the planned one.
  Widget? _whenPlanned() {
    final planned = _month.planned?.day;
    if (planned == null) return null;
    final text = plainDay(planned);
    final days = _draft.creditedOn?.difference(planned).inDays;
    return switch (days) {
      null => Pill(_words.portfolioScheduledOn(text), Tone.grey),
      0 => Pill(_words.portfolioOnTheDay(text), Tone.green),
      > 0 => Pill(_words.portfolioDaysLate(days, text), Tone.amber),
      _ => Pill(_words.portfolioDaysEarly(-days, text), Tone.grey),
    };
  }
}
