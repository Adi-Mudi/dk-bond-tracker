import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/presentation/state/payment_draft.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_data.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/copy_signs.dart';
import 'package:app/features/portfolio/presentation/widgets/find_tools.dart';
import 'package:app/features/portfolio/presentation/widgets/interest_rows.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_form.dart';
import 'package:app/features/portfolio/presentation/widgets/windows.dart';
import 'package:app/l10n/app_localizations.dart';

/// Opens the sheet of one month of one bond.
Future<void> openPayment(
  BuildContext context,
  MonthOfBond place, {
  bool fromMatrix = false,
}) => openLowSheet(context, PaymentSheet(place, fromMatrix: fromMatrix));

/// One month: what is planned, what is saved, or the form Edit Payment.
class PaymentSheet extends ReadingStatefulWidget {
  const PaymentSheet(this.place, {required this.fromMatrix, super.key});

  final MonthOfBond place;
  final bool fromMatrix;

  @override
  ReadingState<PaymentSheet> createState() => _PaymentSheetState();
}

class _PaymentSheetState extends ReadingState<PaymentSheet> {
  late MonthOfBond _place = widget.place;
  final _scroll = ScrollController();

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  void _toTop() {
    if (_scroll.hasClients) _scroll.jumpTo(0);
  }

  void _keep(PaymentDraft draft) =>
      ref.read(paymentDraftsProvider.notifier).keep(_place, draft);

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final answer = ref.watch(paymentProvider(_place));
    final month = answer.value;
    final Widget content;
    if (month != null) {
      content = _month(words, month);
    } else if (answer.hasError && !answer.isLoading) {
      content = Padding(
        padding: const EdgeInsets.all(AppSpace.m),
        child: ErrorStrip(
          words.portfolioPaymentFailed,
          words.loadFailedHelp,
          onRetry: () => ref.invalidate(paymentProvider(_place)),
          onDismiss: () => Navigator.pop(context),
        ),
      );
    } else {
      content = const Padding(
        padding: EdgeInsets.all(AppSpace.m),
        child: CardsLoading(),
      );
    }
    return Semantics(
      scopesRoute: true,
      namesRoute: true,
      explicitChildNodes: true,
      label: words.portfolioPaymentTitle(monthWords(_place.month)),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (month != null)
            Container(
              color: AppColor.accent,
              padding: const EdgeInsets.symmetric(
                horizontal: AppSpace.m,
                vertical: 11,
              ),
              child: Text.rich(
                TextSpan(
                  children: [
                    TextSpan(
                      text: widget.fromMatrix
                          ? words.portfolioCellSelected
                          : words.portfolioPaymentOpened,
                    ),
                    const TextSpan(text: ' '),
                    TextSpan(
                      text: words.portfolioCompanyMonth(
                        month.company,
                        monthWords(month.month),
                      ),
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                  ],
                ),
                style: PortfolioText.help.copyWith(color: AppColor.onAccent),
              ),
            ),
          Flexible(
            child: SingleChildScrollView(
              controller: _scroll,
              padding: month == null
                  ? EdgeInsets.zero
                  : const EdgeInsets.fromLTRB(AppSpace.m, 14, AppSpace.m, 20),
              child: content,
            ),
          ),
        ],
      ),
    );
  }

  Widget _month(AppLocalizations words, PaymentMonth month) {
    final money = Money.watch(ref);
    final draft =
        ref.watch(paymentDraftsProvider.select((all) => all[_place])) ??
        PaymentDraft.of(month);
    final name = monthWords(month.month);
    final planned = month.planned;
    if (month.saved case final saved?) {
      return _saved(words, month, saved, money);
    }
    if (planned == null && !draft.isExit) {
      return _noPayout(words, month, draft, money);
    }
    if (planned != null && !month.isDue && !draft.isHere && !draft.isExit) {
      return _column([
        _head(
          words.portfolioExpectedTitle(name),
          month,
          words.portfolioCycleScheduled(planned.number, plainDay(planned.day)),
        ),
        _Card(
          child: InterestRows(
            (
              grossMinor: planned.grossMinor,
              tdsMinor: planned.tdsMinor,
              netMinor: planned.netMinor,
            ),
            money: money,
            principalMinor: planned.principalMinor,
          ),
        ),
        Text(words.portfolioFewRupees, style: PortfolioText.hint),
        WideButton(
          words.portfolioAlreadyGot,
          isMain: false,
          onTap: () {
            _keep(draft.copyWith(isHere: true));
            _toTop();
          },
        ),
        _endedEarly(words, draft),
        LinkButton(words.close, onTap: () => Navigator.pop(context)),
      ]);
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _head(
          words.portfolioEditTitle(name),
          month,
          planned == null || draft.isExit
              ? words.portfolioPrincipalOf(money(month.principalMinor))
              : words.portfolioCycleAmounts(
                  planned.number,
                  money(planned.grossMinor + planned.principalMinor),
                  money(planned.expectedMinor),
                ),
        ),
        PaymentForm(
          month,
          draft,
          money: money,
          onChanged: _keep,
          onTop: _toTop,
        ),
      ],
    );
  }

  Widget _column(List<Widget> parts) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    spacing: AppSpace.s,
    children: parts,
  );

  Widget _head(String title, PaymentMonth month, String below) => OverhangHost(
    child: SheetTitle(
      title,
      below: [
        CopyTag.company(month.company, month.isin, size: NameSize.sheet),
        CopyTag.isin(month.isin, size: NameSize.sheet),
        const SizedBox(height: 5),
        Text(below, style: PortfolioText.hint),
        const SizedBox(height: AppSpace.xs),
      ],
    ),
  );

  Widget _endedEarly(AppLocalizations words, PaymentDraft draft) => WideButton(
    words.portfolioEndedEarly,
    isMain: false,
    onTap: () {
      _keep(draft.withType(PaymentType.earlyExit));
      _toTop();
    },
  );

  Widget _noPayout(
    AppLocalizations words,
    PaymentMonth month,
    PaymentDraft draft,
    Money money,
  ) {
    final next = month.next;
    final due = month.firstDue;
    return _column([
      _head(
        words.portfolioNoPayoutIn(monthWords(month.month)),
        month,
        switch (month.cycle) {
          PayoutCycle.monthly => words.portfolioPaysMonthly,
          PayoutCycle.quarterly => words.portfolioPaysQuarterly,
          PayoutCycle.halfYearly => words.portfolioPaysHalfYearly,
          PayoutCycle.annual => words.portfolioPaysAnnual,
          PayoutCycle.atMaturity => words.portfolioPaysAtEnd,
          null => '',
        },
      ),
      _Card(
        child: next == null
            ? Text(
                words.portfolioNoLater,
                style: PortfolioText.body.copyWith(color: AppColor.slate),
              )
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  CardTitle(words.portfolioNextAfter),
                  FactRow.of(
                    plainDay(next.day),
                    Text(
                      money(next.expectedMinor),
                      style: PortfolioText.bodyBold,
                    ),
                    isStrong: true,
                  ),
                  const SizedBox(height: 5),
                  Text(words.portfolioAfterTdsNote, style: PortfolioText.hint),
                ],
              ),
      ),
      if (due != null)
        WideButton(
          words.portfolioEnterOf(monthWords(due)),
          onTap: () {
            setState(() => _place = (bondId: month.bondId, month: due));
            _toTop();
          },
        ),
      if (!month.isFinished) _endedEarly(words, draft),
      LinkButton(words.close, onTap: () => Navigator.pop(context)),
    ]);
  }

  Widget _saved(
    AppLocalizations words,
    PaymentMonth month,
    SavedPayment saved,
    Money money,
  ) {
    final title = words.portfolioPaymentTitle(monthWords(month.month));
    final close = WideButton(words.close, onTap: () => Navigator.pop(context));
    if (saved is NotForMe) {
      return _column([
        _head(title, month, words.portfolioSavedNoChange),
        _Card(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            spacing: 5,
            children: [
              Text(words.portfolioNotForMe, style: PortfolioText.bodyBold),
              Text(
                words.portfolioSellerGotIt(
                  plainDay(month.purchasedOn),
                  plainDay(month.planned?.day ?? month.month),
                ),
                style: PortfolioText.hint,
              ),
            ],
          ),
        ),
        close,
      ]);
    }
    return _column([
      _head(title, month, words.portfolioPaymentNoChange),
      _Card(
        child: Column(
          children: [
            for (final (name, value) in _savedRows(words, saved, money))
              FactRow(name, value),
          ],
        ),
      ),
      _CorrectLater(words),
      close,
    ]);
  }

  List<(String, String)> _savedRows(
    AppLocalizations words,
    SavedPayment saved,
    Money money,
  ) => switch (saved) {
    NotForMe() => const [],
    EarlyExit() => [
      (words.portfolioPaymentType, words.portfolioTypeExit),
      (words.portfolioExitDate, plainDay(saved.on)),
      (words.portfolioProceeds, money(saved.proceedsMinor)),
      (words.portfolioExitReason, words.exitReason(saved.reason)),
      (words.portfolioExitRemark, saved.remark),
    ],
    ReceivedPayment() => [
      (words.portfolioAmountReceived, money(saved.amountMinor)),
      (words.portfolioPaymentType, words.paymentType(saved.type)),
      (words.portfolioAfterTds, money(saved.interestMinor)),
      (words.portfolioTds, money(saved.tdsMinor)),
      (
        words.portfolioPrincipalRow,
        saved.principalMinor == 0
            ? words.portfolioNotKnown
            : money(saved.principalMinor),
      ),
      (
        words.portfolioTotalBeforeTds,
        money(saved.amountMinor + saved.tdsMinor),
      ),
      (words.portfolioCreditDate, plainDay(saved.creditedOn)),
      (words.portfolioRemarks, words.remark(saved.remark)),
      (words.portfolioNote, saved.note ?? words.portfolioNotKnown),
    ],
  };
}

/// A card with the gaps of the sheet.
class _Card extends StatelessWidget {
  const _Card({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.xs, bottom: 6),
    child: AppCard(child: child),
  );
}

/// The correction of a payment is a later part of the app.
class _CorrectLater extends StatelessWidget {
  const _CorrectLater(this.words);

  final AppLocalizations words;

  @override
  Widget build(BuildContext context) => CustomPaint(
    foregroundPainter: const BrokenLine(radius: AppRadius.button),
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 7),
      child: Ends(
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              words.portfolioCorrect,
              style: PortfolioText.helpBold.copyWith(color: AppColor.slate),
            ),
            Text(
              words.portfolioCorrectHelp,
              style: PortfolioText.help.copyWith(color: AppColor.slate),
            ),
          ],
        ),
        Text(
          words.comingSoon,
          style: PortfolioText.label.copyWith(
            color: AppColor.warning,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    ),
  );
}
