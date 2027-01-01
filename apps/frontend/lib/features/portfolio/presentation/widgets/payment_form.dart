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
  final _focus = {for (final field in PayField.values) field: FocusNode()};
  final _noteFocus = FocusNode();
  final _places = {for (final field in PayField.values) field: GlobalKey()};

  /// Amounts the cursor has left: a mistake in them is told now.
  final Set<PayField> _left = {};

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
    for (final field in [PayField.amount, PayField.proceeds]) {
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

  PaymentCheck get _check =>
      PaymentCheck(_words, _month, _draft, today: ref.read(todayProvider)());

  String? _errorOf(PayField field) => _check.isEmpty(field)
      ? (_tried ? _words.needed : null)
      : _tried || _left.contains(field) || PayField.days.contains(field)
      ? _check.mistake(field)
      : null;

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
      // Another window can have stored this month; then the sheet shows it.
      ref.invalidate(paymentProvider(_place));
      return widget.onTop();
    }
    ref.read(paymentDraftsProvider.notifier).drop(_place);
    reloadPortfolio(ref);
    ref.read(toastProvider.notifier).show(told);
    Navigator.pop(context);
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
            onChanged: widget.onChanged,
          ),
        ),
        const SizedBox(height: 14),
        if (!_draft.isExit) ...[
          AppCard(
            band: CardBand(_words.portfolioNoteBand, tag: _words.optional),
            child: LongField(
              _words.portfolioNote,
              _draft.note,
              _noteFocus,
              (text) => widget.onChanged(_draft.copyWith(note: text)),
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
        LinkButton(_words.cancel, onTap: () => Navigator.pop(context)),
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
