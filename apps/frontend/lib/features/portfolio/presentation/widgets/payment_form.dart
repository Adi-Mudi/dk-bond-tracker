import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/card_band.dart';
import 'package:app/core/widgets/jump_to.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/core/widgets/window_route.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';
import 'package:app/features/portfolio/presentation/state/payment_draft.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_data.dart';
import 'package:app/features/portfolio/presentation/state/today.dart';
import 'package:app/features/portfolio/presentation/widgets/breakdown.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/features/portfolio/presentation/widgets/pay_fields.dart';
import 'package:app/features/portfolio/presentation/widgets/windows.dart';
import 'package:app/features/portfolio/presentation/widgets/missing_fields.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_check.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_fields.dart';
import 'package:app/l10n/app_localizations.dart';

/// The fields of Edit Payment, for a payment and for an early exit.
class PaymentForm extends ReadingStatefulWidget {
  const PaymentForm(
    this.month,
    this.draft, {
    required this.money,
    required this.onChanged,
    required this.onCancel,
    required this.onTop,
    super.key,
  });

  final PaymentMonth month;
  final PaymentDraft draft;
  final Money money;
  final ValueChanged<PaymentDraft> onChanged;

  /// Closes the sheet and drops what was typed.
  final VoidCallback onCancel;

  /// Shows the begin of the sheet.
  final VoidCallback onTop;

  @override
  ReadingState<PaymentForm> createState() => _PaymentFormState();
}

enum _Failed { save, notForMe }

class _PaymentFormState extends ReadingState<PaymentForm> {
  final _focus = {for (final field in PayField.values) field: FocusNode()};
  final _places = {for (final field in PayField.values) field: GlobalKey()};

  /// Amounts the cursor has left: a mistake in them is told now.
  final Set<PayField> _left = {};

  /// Save was tapped once: what is missing is marked.
  bool _tried = false;
  _Failed? _failed;

  /// What the engine refused; a new value takes it away.
  Map<PayField, Refusal> _refused = const {};
  late final _notForMeKey = ref.read(portfolioRepositoryProvider).newKey();

  PaymentMonth get _month => widget.month;
  PaymentDraft get _draft => widget.draft;
  AppLocalizations get _words => AppLocalizations.of(context);
  MonthOfBond get _place => (bondId: _month.bondId, month: _month.month);

  @override
  void initState() {
    super.initState();
    for (final field in [PayField.amount, PayField.proceeds]) {
      final focus = _focus[field]!;
      focus.addListener(() {
        if (!focus.hasFocus && _left.add(field)) setState(() {});
      });
    }
  }

  @override
  void dispose() {
    for (final focus in _focus.values) {
      focus.dispose();
    }
    super.dispose();
  }

  PaymentCheck get _check => PaymentCheck(
    _words,
    _month,
    _draft,
    today: ref.read(todayProvider)(),
    money: widget.money,
    refused: _refused,
  );

  void _change(PaymentDraft next) {
    final now = _draft;
    setState(() {
      _refused = {
        for (final MapEntry(:key, :value) in _refused.entries)
          if (next.valueOf(key) == now.valueOf(key)) key: value,
      };
    });
    widget.onChanged(next);
  }

  String? _errorOf(PayField field) => _check.isEmpty(field)
      ? (_tried ? _words.needed : null)
      : _tried || _left.contains(field) || PayField.days.contains(field)
      ? _check.mistake(field) ?? _check.refusal(field)
      : _check.refusal(field);

  void _jump(PayField field) {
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
    final isRight = _check.isRight;
    setState(() {
      _tried = true;
      _failed = null;
      _refused = const {};
    });
    if (!isRight) return widget.onTop();
    if (!_draft.isExit && _split?.problem != null) {
      return _jump(PayField.amount);
    }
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
    // An exit can stand in a later month; the question names it.
    final place = switch (entry) {
      ExitEntry(:final exit) => _month.monthOfExit(exit.on),
      _ => _month.month,
    };
    final done = await askFirst(
      context,
      // The owner checks the amount, also while the eye is closed.
      title: Text(
        _words.portfolioSaveAsk(rupees(amount), monthWords(place)),
        style: PortfolioText.heading,
      ),
      yes: _words.portfolioSavePayment,
      busy: _words.portfolioSaving,
      onYes: () => _send(entry, key),
    );
    if (mounted) _after(done, _Failed.save, _words.portfolioPaymentSaved);
  }

  /// True when the payment is stored.
  Future<bool> _send(PaymentEntry entry, String key) async {
    final store = ref.read(portfolioRepositoryProvider);
    final answer = await store.save(
      _month.bondId,
      _month.month,
      entry,
      key: key,
    );
    _refused = switch (answer) {
      PaymentSaved() => const {},
      // Only a box of the open form can show its reason.
      PaymentNotSaved(:final refused) when entry is! NotForMeEntry => {
        for (final MapEntry(:key, :value) in refused.entries)
          if (_check.wanted.contains(key)) key: value,
      },
      PaymentNotSaved() => const {},
    };
    return answer is PaymentSaved;
  }

  Future<void> _notForMe() async {
    setState(() => _failed = null);
    final done = await askFirst(
      context,
      title: Text(
        _words.portfolioNotForMeAsk(monthWords(_month.month)),
        style: PortfolioText.heading,
      ),
      texts: [_words.portfolioNotForMeHelp],
      yes: _words.portfolioNotForMeYes,
      busy: _words.portfolioSaving,
      onYes: () => _send(const NotForMeEntry(), _notForMeKey),
    );
    if (mounted) _after(done, _Failed.notForMe, _words.portfolioNotForMeSaved);
  }

  /// [done] is null when the owner went back.
  void _after(bool? done, _Failed failed, String told) {
    if (done == null) return;
    if (!done) {
      // A refused value has its reason at its box.
      setState(() => _failed = _refused.isEmpty ? failed : null);
      // It can be stored all the same: then its answer was lost, or another
      // window was first. Every page reads it again.
      reloadPortfolio(ref);
      return widget.onTop();
    }
    ref.read(paymentDraftsProvider.notifier).drop(_place);
    reloadPortfolio(ref);
    ref.read(toastProvider.notifier).show(told);
    closeWindow(context);
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: AppSpace.s),
        if (_tried) MissingFields(_check, onJump: _jump),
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
          child: PaymentFields(
            _check,
            split: _split,
            money: widget.money,
            places: _places,
            focus: _focus,
            errorOf: _errorOf,
            onChanged: _change,
          ),
        ),
        const SizedBox(height: 14),
        if (!_draft.isExit) ...[
          AppCard(
            band: CardBand(_words.portfolioNoteBand, tag: _words.optional),
            child: KeyedSubtree(
              key: _places[PayField.note],
              child: LongField(
                _words.portfolioNote,
                _draft.note,
                _focus[PayField.note]!,
                (text) => _change(_draft.copyWith(note: text)),
                error: _errorOf(PayField.note),
              ),
            ),
          ),
          const SizedBox(height: 14),
        ],
        WideButton(_words.portfolioSavePayment, onTap: () => _save().ignore()),
        if (!_draft.isExit && _canBeOfSeller) ...[
          const SizedBox(height: AppSpace.m),
          _nothingInBank(),
        ],
        const SizedBox(height: AppSpace.s),
        LinkButton(_words.cancel, onTap: widget.onCancel),
      ],
    );
  }

  /// Only interest can go to the seller: without the payment that brings the
  /// principal back the bond would never end.
  bool get _canBeOfSeller => switch (_month.planned) {
    PlannedPayout(number: 1, principalMinor: 0) => _month.isDue,
    _ => false,
  };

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
