import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/card_band.dart';
import 'package:app/core/widgets/jump_to.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';
import 'package:app/features/portfolio/domain/usecases/typed_amount.dart';
import 'package:app/features/portfolio/presentation/state/payment_draft.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_data.dart';
import 'package:app/features/portfolio/presentation/state/today.dart';
import 'package:app/features/portfolio/presentation/widgets/breakdown.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/features/portfolio/presentation/widgets/pay_fields.dart';
import 'package:app/features/portfolio/presentation/widgets/windows.dart';
import 'package:app/l10n/app_localizations.dart';

extension PaymentWords on AppLocalizations {
  String paymentType(PaymentType type) => switch (type) {
    PaymentType.netInterest => portfolioAfterTds,
    PaymentType.grossInterest => portfolioTypeGross,
    PaymentType.interestAndPrincipal => portfolioTypeBoth,
    PaymentType.principal => portfolioTypePrincipal,
    PaymentType.maturity => portfolioTypeMaturity,
    PaymentType.earlyExit => portfolioTypeExit,
  };

  String remark(Remark remark) => switch (remark) {
    Remark.onTime => portfolioOnTime,
    Remark.lateBankHoliday => portfolioLateHoliday,
    Remark.lateOther => portfolioLateOther,
    Remark.tdsAdjusted => portfolioTdsAdjusted,
    Remark.other => portfolioOther,
  };

  String exitReason(ExitReason reason) => switch (reason) {
    ExitReason.marketSale => portfolioMarketSale,
    ExitReason.issuerCall => portfolioIssuerCall,
    ExitReason.putExercised => portfolioPutExercised,
    ExitReason.other => portfolioOther,
  };

  String _amountProblem(AmountProblem problem, String name) =>
      switch (problem) {
        AmountProblem.notNumber => portfolioNotNumber(name),
        AmountProblem.notAboveZero => portfolioNotAboveZero(name),
        AmountProblem.tooManyDecimals => portfolioTwoDecimals(name),
        AmountProblem.tooLarge => portfolioTooLarge(name),
      };
}

/// What has to be filled in, in the order of the form.
enum _Field { amount, creditedOn, remark, exitOn, proceeds, reason, exitRemark }

const _longestText = 200;

/// The fields of Edit Payment, for a payment and for an early exit.
class PaymentForm extends ReadingStatefulWidget {
  const PaymentForm(
    this.month,
    this.draft, {
    required this.money,
    required this.onChanged,
    required this.onTop,
    super.key,
  });

  final PaymentMonth month;
  final PaymentDraft draft;
  final Money money;
  final ValueChanged<PaymentDraft> onChanged;

  /// Shows the begin of the sheet.
  final VoidCallback onTop;

  @override
  ReadingState<PaymentForm> createState() => _PaymentFormState();
}

enum _Failed { save, notForMe }

class _PaymentFormState extends ReadingState<PaymentForm> {
  final _focus = {for (final field in _Field.values) field: FocusNode()};
  final _noteFocus = FocusNode();
  final _places = {for (final field in _Field.values) field: GlobalKey()};

  /// Amounts the cursor has left: a mistake in them is told now.
  final Set<_Field> _left = {};

  /// Save was tapped once: what is missing is marked.
  bool _tried = false;
  _Failed? _failed;
  late final _notForMeKey = ref.read(portfolioRepositoryProvider).newKey();

  PaymentMonth get _month => widget.month;
  PaymentDraft get _draft => widget.draft;
  AppLocalizations get _words => AppLocalizations.of(context);
  MonthOfBond get _place => (bondId: _month.bondId, month: _month.month);

  @override
  void initState() {
    super.initState();
    for (final field in [_Field.amount, _Field.proceeds]) {
      final focus = _focus[field]!;
      focus.addListener(() {
        if (!focus.hasFocus && _left.add(field)) setState(() {});
      });
    }
  }

  @override
  void dispose() {
    for (final focus in [..._focus.values, _noteFocus]) {
      focus.dispose();
    }
    super.dispose();
  }

  List<_Field> get _wanted => _draft.isExit
      ? const [_Field.exitOn, _Field.proceeds, _Field.reason, _Field.exitRemark]
      : const [_Field.amount, _Field.creditedOn, _Field.remark];

  bool _isEmpty(_Field field) => switch (field) {
    _Field.amount => _draft.amount.trim().isEmpty,
    _Field.creditedOn => _draft.creditedOn == null,
    _Field.remark => _draft.remark == null,
    _Field.exitOn => _draft.exitOn == null,
    _Field.proceeds => _draft.proceeds.trim().isEmpty,
    _Field.reason => _draft.exitReason == null,
    _Field.exitRemark => _draft.exitRemark.trim().isEmpty,
  };

  String? _mistake(_Field field) => switch (field) {
    _Field.amount => switch (readAmount(_draft.amount).problem) {
      final problem? => _words._amountProblem(problem, _words.portfolioAmount),
      null => null,
    },
    _Field.proceeds => switch (readAmount(_draft.proceeds).problem) {
      final problem? => _words._amountProblem(
        problem,
        _words.portfolioProceeds,
      ),
      null => null,
    },
    _Field.creditedOn => _dayMistake(_draft.creditedOn, _nameOf(field)),
    _Field.exitOn => _dayMistake(_draft.exitOn, _nameOf(field)),
    _ => null,
  };

  String? _dayMistake(DateTime? day, String name) => day == null
      ? null
      : switch (checkDay(
          day,
          purchasedOn: _month.purchasedOn,
          today: ref.read(todayProvider)(),
        )) {
          DayProblem.inFuture => _words.portfolioInFuture(name),
          DayProblem.beforePurchase => _words.portfolioBeforePurchase(
            name,
            plainDay(_month.purchasedOn),
          ),
          null => null,
        };

  String? _errorOf(_Field field) => _isEmpty(field)
      ? (_tried ? _words.needed : null)
      : _tried || _left.contains(field) || _isDay(field)
      ? _mistake(field)
      : null;

  bool _isDay(_Field field) =>
      field == _Field.creditedOn || field == _Field.exitOn;

  String _nameOf(_Field field) => switch (field) {
    _Field.amount => _words.portfolioAmountInBank,
    _Field.creditedOn => _words.portfolioCreditDate,
    _Field.remark => _words.portfolioRemarks,
    _Field.exitOn => _words.portfolioExitDate,
    _Field.proceeds => _words.portfolioProceeds,
    _Field.reason => _words.portfolioExitReason,
    _Field.exitRemark => _words.portfolioExitRemark,
  };

  void _jump(_Field field) {
    final place = _places[field]!.currentContext;
    if (place != null) {
      Scrollable.ensureVisible(
        place,
        duration: MediaQuery.disableAnimationsOf(context)
            ? Duration.zero
            : Durations.short4,
        alignment: 0.1,
      ).ignore();
    }
    jumpTo(_focus[field]!);
  }

  PaymentSplit? get _split => switch (_draft.amountMinor) {
    final minor? => splitPayment(
      minor,
      _month,
      type: _draft.type,
      tds: _draft.tds,
    ),
    null => null,
  };

  Future<void> _save() async {
    final isWrong = _wanted.any(
      (field) => _isEmpty(field) || _mistake(field) != null,
    );
    setState(() {
      _tried = true;
      _failed = null;
    });
    if (isWrong) return widget.onTop();
    if (!_draft.isExit && _split?.problem != null) return _jump(_Field.amount);
    FocusScope.of(context).unfocus();
    final entry = _draft.entry!;
    final store = ref.read(portfolioRepositoryProvider);
    final key = _draft.key ?? store.newKey();
    widget.onChanged(_draft.copyWith(key: key));
    final amount = switch (entry) {
      ExitEntry(:final exit) => exit.proceedsMinor,
      ReceivedEntry(:final amountMinor) => amountMinor,
      NotForMeEntry() => 0,
    };
    final done = await askFirst(
      context,
      // The owner checks the amount, also while the eye is closed.
      title: Text(
        _words.portfolioSaveAsk(rupees(amount), monthWords(_month.month)),
        style: PortfolioText.heading,
      ),
      yes: _words.portfolioSavePayment,
      busy: _words.portfolioSaving,
      onYes: () => store.save(_month.bondId, _month.month, entry, key: key),
    );
    if (mounted) _after(done, _Failed.save, _words.portfolioPaymentSaved);
  }

  Future<void> _notForMe() async {
    setState(() => _failed = null);
    final store = ref.read(portfolioRepositoryProvider);
    final done = await askFirst(
      context,
      title: Text(
        _words.portfolioNotForMeAsk(monthWords(_month.month)),
        style: PortfolioText.heading,
      ),
      texts: [_words.portfolioNotForMeHelp],
      yes: _words.portfolioNotForMeYes,
      busy: _words.portfolioSaving,
      onYes: () => store.save(
        _month.bondId,
        _month.month,
        const NotForMeEntry(),
        key: _notForMeKey,
      ),
    );
    if (mounted) _after(done, _Failed.notForMe, _words.portfolioNotForMeSaved);
  }

  /// [done] is null when the owner went back.
  void _after(bool? done, _Failed failed, String told) {
    if (done == null) return;
    if (!done) {
      setState(() => _failed = failed);
      return widget.onTop();
    }
    ref.read(paymentDraftsProvider.notifier).drop(_place);
    reloadPortfolio(ref);
    ref.read(toastProvider.notifier).show(told);
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final first = _month.planned?.number == 1;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: AppSpace.s),
        if (_tried) _missing(),
        if (_failed case final failed?)
          ErrorStrip(
            _words.portfolioSaveFailed,
            _words.portfolioSaveFailedHelp,
            onRetry: () =>
                (failed == _Failed.save ? _save() : _notForMe()).ignore(),
            onDismiss: () => setState(() => _failed = null),
          ),
        AppCard(
          band: CardBand(
            _draft.isExit
                ? _words.portfolioExitBand
                : _words.portfolioPaymentBand,
            tag: _words.allNeeded,
            strong: true,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: _draft.isExit ? _exitFields() : _paymentFields(first),
          ),
        ),
        const SizedBox(height: 14),
        if (!_draft.isExit) ...[
          AppCard(
            band: CardBand(_words.portfolioNoteBand, tag: _words.optional),
            child: _wordField(
              _words.portfolioNote,
              _draft.note,
              _noteFocus,
              (text) => widget.onChanged(_draft.copyWith(note: text)),
            ),
          ),
          const SizedBox(height: 14),
        ],
        WideButton(_words.portfolioSavePayment, onTap: () => _save().ignore()),
        if (!_draft.isExit && first && _month.isDue) ...[
          const SizedBox(height: AppSpace.m),
          _nothingInBank(),
        ],
        const SizedBox(height: AppSpace.s),
        LinkButton(_words.cancel, onTap: () => Navigator.pop(context)),
      ],
    );
  }

  Widget _missing() {
    final open = [
      for (final field in _wanted)
        if (_isEmpty(field) || _mistake(field) != null) field,
    ];
    if (open.isEmpty) return const SizedBox.shrink();
    final empty = open.where(_isEmpty).length;
    final wrong = open.length - empty;
    return RedBox(
      title: empty == 0
          ? _words.portfolioCheckMarked
          : wrong == 0
          ? _words.detailsNeeded(empty)
          : _words.portfolioNeededAndWrong(empty, wrong),
      children: [
        Wrap(
          spacing: 14,
          children: [
            for (final field in open)
              TextButton(
                style: TextButton.styleFrom(
                  foregroundColor: AppColor.error,
                  minimumSize: const Size.square(AppSize.touch),
                  padding: EdgeInsets.zero,
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  textStyle: PortfolioText.chip.copyWith(
                    decoration: TextDecoration.underline,
                  ),
                ),
                onPressed: () => _jump(field),
                child: Text(_nameOf(field)),
              ),
          ],
        ),
      ],
    );
  }

  Widget _frame(_Field field, Widget child, {Widget? beside, String? error}) =>
      KeyedSubtree(
        key: _places[field],
        child: FieldFrame(
          _nameOf(field),
          beside: beside,
          error: error ?? _errorOf(field),
          child: child,
        ),
      );

  Widget _amount(
    _Field field,
    String text,
    String hint,
    PaymentDraft Function(String) next,
  ) => _frame(
    field,
    TypeField.amount(
      name: _nameOf(field),
      text: text,
      hint: hint,
      focus: _focus[field]!,
      isHidden: widget.money.isHidden,
      isWrong: _errorOf(field) != null,
      onChanged: (text) => widget.onChanged(next(text)),
    ),
  );

  Widget _day(
    _Field field,
    DateTime? day,
    PaymentDraft Function(DateTime) next, {
    Widget? beside,
  }) => _frame(
    field,
    DayField(
      name: _nameOf(field),
      day: day,
      first: _month.purchasedOn,
      today: ref.watch(todayProvider)(),
      focus: _focus[field]!,
      isWrong: _errorOf(field) != null,
      onChosen: (day) => widget.onChanged(next(day)),
    ),
    beside: beside,
  );

  Widget _answers<T>(
    _Field field,
    Map<T, String> answers,
    T? chosen,
    PaymentDraft Function(T) next,
  ) => _frame(
    field,
    Focus(
      focusNode: _focus[field],
      skipTraversal: true,
      child: ChipRows([
        for (final MapEntry(key: value, value: name) in answers.entries)
          AnswerChip(
            value == chosen ? _words.portfolioChosen(name) : name,
            spoken: name,
            isOn: value == chosen,
            onTap: () => widget.onChanged(next(value)),
          ),
      ]),
    ),
  );

  Widget _wordField(
    String name,
    String text,
    FocusNode focus,
    ValueChanged<String> onChanged, {
    String hint = '',
    String? error,
  }) => FieldFrame(
    name,
    beside: Text(
      _words.portfolioLength(text.length, _longestText),
      style: PortfolioText.hint,
    ),
    error: error,
    child: TypeField.words(
      name: name,
      text: text,
      hint: hint,
      focus: focus,
      longest: _longestText,
      isWrong: error != null,
      onChanged: onChanged,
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
        widget.money(minor),
      ),
      _ => _words.paymentType(type),
    };
    return FieldFrame(
      _words.portfolioPaymentType,
      beside: pill,
      child: ChoiceBox(
        name: _words.portfolioPaymentType,
        text: nameOf(_draft.type),
        chosen: _draft.type,
        choices: [
          for (final type in offeredTypes(minor, _month)) (type, nameOf(type)),
        ],
        onChosen: (type) => widget.onChanged(_draft.withType(type)),
      ),
    );
  }

  List<Widget> _exitFields() => [
    _type(),
    _day(_Field.exitOn, _draft.exitOn, (day) => _draft.copyWith(exitOn: day)),
    _amount(
      _Field.proceeds,
      _draft.proceeds,
      _words.portfolioProceedsHint,
      (text) => _draft.copyWith(proceeds: text),
    ),
    _answers(
      _Field.reason,
      {for (final one in ExitReason.values) one: _words.exitReason(one)},
      _draft.exitReason,
      (reason) => _draft.copyWith(exitReason: reason),
    ),
    KeyedSubtree(
      key: _places[_Field.exitRemark],
      child: _wordField(
        _nameOf(_Field.exitRemark),
        _draft.exitRemark,
        _focus[_Field.exitRemark]!,
        (text) => widget.onChanged(_draft.copyWith(exitRemark: text)),
        hint: _words.portfolioExitRemarkHint,
        error: _errorOf(_Field.exitRemark),
      ),
    ),
    const SizedBox(height: 5),
    Text(_words.portfolioExitHelp, style: PortfolioText.hint),
  ];

  List<Widget> _paymentFields(bool first) => [
    _amount(
      _Field.amount,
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
      _TdsSwitch(
        isOn: _draft.tds,
        onChanged: (on) => widget.onChanged(_draft.withTds(on: on)),
      ),
    ),
    _type(),
    const SizedBox(height: 12),
    Breakdown(
      _month,
      _split,
      type: _draft.type,
      isTyped: _draft.amount.trim().isNotEmpty,
      money: widget.money,
    ),
    _day(
      _Field.creditedOn,
      _draft.creditedOn,
      (day) => _draft.copyWith(creditedOn: day),
      beside: _whenPlanned(),
    ),
    _answers(
      _Field.remark,
      {for (final one in Remark.values) one: _words.remark(one)},
      _draft.remark,
      (remark) => _draft.copyWith(remark: remark),
    ),
  ];

  Widget _suggestions(PlannedPayout planned) {
    Widget chip(String Function(String) text, int minor) => AnswerChip(
      text(widget.money(minor)),
      onTap: () => widget.onChanged(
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

  Widget _nothingInBank() => Container(
    padding: const EdgeInsets.symmetric(horizontal: 11, vertical: AppSpace.s),
    decoration: greyBox,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(_words.portfolioNothingInBank, style: PortfolioText.helpBold),
        Text(
          _words.portfolioSellerCanGet(plainDay(_month.purchasedOn)),
          style: PortfolioText.hint,
        ),
        const SizedBox(height: AppSpace.s),
        WideButton(
          _words.portfolioNotForMeButton,
          isMain: false,
          onTap: () => _notForMe().ignore(),
        ),
      ],
    ),
  );
}

/// 10% or nothing.
class _TdsSwitch extends StatelessWidget {
  const _TdsSwitch({required this.isOn, required this.onChanged});

  final bool isOn;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      foregroundDecoration: BoxDecoration(
        border: Border.all(color: AppColor.accent),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      clipBehavior: Clip.antiAlias,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (final (on, text) in [
            (true, words.portfolioTdsOn),
            (false, words.portfolioTdsOff),
          ])
            Semantics(
              container: true,
              button: true,
              selected: on == isOn,
              label: words.portfolioTds,
              child: Material(
                color: on == isOn ? AppColor.accent : AppColor.surface,
                child: InkWell(
                  onTap: () => onChanged(on),
                  child: Container(
                    constraints: const BoxConstraints(
                      minWidth: 58,
                      minHeight: AppSize.touch,
                    ),
                    padding: const EdgeInsets.symmetric(horizontal: 6),
                    child: Center(
                      widthFactor: 1,
                      heightFactor: 1,
                      child: Text(
                        text,
                        style: PortfolioText.button.copyWith(
                          color: on == isOn ? AppColor.onAccent : null,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
