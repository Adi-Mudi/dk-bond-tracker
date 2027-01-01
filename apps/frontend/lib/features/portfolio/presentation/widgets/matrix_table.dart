import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/month_totals.dart';
import 'package:app/features/portfolio/presentation/widgets/copy_signs.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_sheet.dart';
import 'package:app/l10n/app_localizations.dart';

/// The months of every shown bond, and their totals.
class MatrixTable extends StatefulWidget {
  const MatrixTable({
    required this.rows,
    required this.months,
    required this.thisMonth,
    required this.money,
    required this.onBond,
    super.key,
  });

  final List<(HeldBond, CashflowRow)> rows;
  final List<DateTime> months;
  final DateTime thisMonth;
  final Money money;
  final ValueChanged<String> onBond;

  @override
  State<MatrixTable> createState() => _MatrixTableState();
}

/// The first column stays while the months move below it. The table is built
/// from right to left, so that this column is drawn last and lies on top.
class _MatrixTableState extends State<MatrixTable> {
  final _scroll = ScrollController();

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  Widget _stays(Widget child) => AnimatedBuilder(
    animation: _scroll,
    builder: (context, child) => Transform.translate(
      offset: Offset(_scroll.hasClients ? _scroll.offset : 0, 0),
      child: child,
    ),
    child: child,
  );

  Widget _box(Widget child, Color color, {bool isName = false}) => Container(
    constraints: const BoxConstraints(minWidth: 96),
    padding: EdgeInsets.fromLTRB(AppSpace.s, 9, isName ? 0 : AppSpace.s, 9),
    alignment: isName ? Alignment.centerLeft : Alignment.center,
    decoration: BoxDecoration(
      color: color,
      border: const Border(
        right: BorderSide(color: AppColor.hairline),
        bottom: BorderSide(color: AppColor.hairline),
      ),
    ),
    child: child,
  );

  TableRow _row(Widget name, List<Widget> months) => TableRow(
    children: [
      ...months.reversed,
      Directionality(textDirection: TextDirection.ltr, child: _stays(name)),
    ],
  );

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final head = PortfolioText.tag;
    return SingleChildScrollView(
      controller: _scroll,
      scrollDirection: Axis.horizontal,
      physics: const ClampingScrollPhysics(),
      child: Table(
        textDirection: TextDirection.rtl,
        defaultColumnWidth: const IntrinsicColumnWidth(),
        defaultVerticalAlignment: TableCellVerticalAlignment.intrinsicHeight,
        columnWidths: {
          widget.months.length: FixedColumnWidth(
            largeLetters(context) ? 190 : 176,
          ),
        },
        children: [
          _row(
            _box(
              Text(words.portfolioIssuerColumn, style: head),
              AppColor.cardBand,
              isName: true,
            ),
            [
              for (final month in widget.months)
                _box(
                  Text(monthWords(month), style: head),
                  month == widget.thisMonth
                      ? PortfolioColor.thisMonthHead
                      : AppColor.cardBand,
                ),
            ],
          ),
          _row(
            _box(
              Text(
                words.portfolioTotalInflow,
                style: head.copyWith(fontWeight: FontWeight.w700),
              ),
              AppColor.surface,
              isName: true,
            ),
            [
              for (final (column, month) in widget.months.indexed)
                _box(_total(words, column, month), _back(month)),
            ],
          ),
          for (final (bond, row) in widget.rows)
            _row(_name(words, bond), [
              for (final cell in row.cells) _cell(words, bond, row, cell),
            ]),
        ],
      ),
    );
  }

  Color _back(DateTime month) =>
      month == widget.thisMonth ? PortfolioColor.thisMonth : AppColor.surface;

  Widget _total(AppLocalizations words, int column, DateTime month) {
    final total = totalOf([for (final (_, row) in widget.rows) row], column);
    return MergeSemantics(
      child: Semantics(
        label: monthWords(month),
        child: Column(
          children: [
            Text(
              widget.money(total.inflowMinor),
              style: PortfolioText.tag.copyWith(fontWeight: FontWeight.w700),
            ),
            if (total.tdsMinor > 0)
              Text(
                words.portfolioTdsOf(widget.money(total.tdsMinor)),
                style: PortfolioText.hint,
              ),
            if (total.dueMinor > 0)
              Text(
                words.portfolioDueOf(widget.money(total.dueMinor)),
                style: PortfolioText.hint.copyWith(color: AppColor.error),
              ),
          ],
        ),
      ),
    );
  }

  Widget _name(AppLocalizations words, HeldBond bond) {
    final state = words.state(bond.state);
    final isDim = bond.state == BondState.matured;
    void open() => widget.onBond(bond.id);
    return Semantics(
      container: true,
      explicitChildNodes: true,
      button: true,
      label: words.portfolioOpen(bond.company, state),
      onTap: open,
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        excludeFromSemantics: true,
        onTap: open,
        child: OverhangHost(
          child: _box(
            Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              spacing: AppSpace.xxs,
              children: [
                CopyTag.company(
                  bond.company,
                  bond.isin,
                  size: NameSize.matrix,
                  isDim: isDim,
                ),
                CopyTag.isin(bond.isin, size: NameSize.matrix, isDim: isDim),
                Wrap(
                  spacing: AppSpace.xs,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Pill(state, toneOf(bond.state)),
                    Text(
                      bond.rating ?? words.unrated,
                      style: bond.ratingLowered
                          ? PortfolioText.tag.copyWith(
                              color: AppColor.error,
                              fontWeight: FontWeight.w700,
                            )
                          : PortfolioText.hint.copyWith(color: AppColor.ink),
                    ),
                  ],
                ),
              ],
            ),
            isDim ? PortfolioColor.dimCard : AppColor.surface,
            isName: true,
          ),
        ),
      ),
    );
  }

  Widget _cell(
    AppLocalizations words,
    HeldBond bond,
    CashflowRow row,
    CashflowCell cell,
  ) {
    final month = monthWords(cell.month);
    if (row.notOwned(cell)) {
      return Semantics(
        container: true,
        label: words.portfolioCellNotOwned(bond.company, month),
        child: _box(const SizedBox.shrink(), PortfolioColor.notOwned),
      );
    }
    final back = bond.state == BondState.matured
        ? PortfolioColor.dimCard
        : _back(cell.month);
    return Semantics(
      container: true,
      button: true,
      label: words.portfolioCellOf(bond.company, month),
      child: Material(
        color: back,
        child: InkWell(
          onTap: () => openPayment(context, (
            bondId: bond.id,
            month: cell.month,
          ), fromMatrix: true).ignore(),
          child: _box(
            ConstrainedBox(
              constraints: const BoxConstraints(minHeight: AppSize.touch),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: _inside(words, row, cell),
              ),
            ),
            Colors.transparent,
          ),
        ),
      ),
    );
  }

  List<Widget> _inside(
    AppLocalizations words,
    CashflowRow row,
    CashflowCell cell,
  ) {
    final bought = row.boughtIn(cell.month)
        ? shortDayWords(row.purchasedOn)
        : null;
    Text small(String text, [Color? color]) => Text(
      text,
      textAlign: TextAlign.center,
      style: PortfolioText.hint.copyWith(color: color),
    );
    final amount = widget.money(cell.amountMinor);
    final day = switch (cell.day) {
      final day? => shortDayWords(day),
      null => '',
    };
    if (cell.kind == CellKind.none) {
      return [
        small(
          bought == null
              ? words.portfolioNoPayout
              : words.portfolioCellBoughtTwoLines(bought),
        ),
      ];
    }
    final paid = Text(
      words.portfolioCellPaid(amount),
      style: PortfolioText.tag.copyWith(
        color: AppColor.success,
        fontWeight: FontWeight.w700,
      ),
    );
    return [
      if (bought != null) small(words.portfolioCellBought(bought)),
      ...switch (cell.kind) {
        CellKind.scheduled => [
          Pill(words.portfolioCellScheduled(day), Tone.blue),
          small(amount),
        ],
        CellKind.due => [
          Pill(words.portfolioCellDue(day), Tone.red),
          small(amount, AppColor.error),
        ],
        CellKind.matured => [Pill(words.portfolioMatured, Tone.grey), paid],
        CellKind.notForMe => [
          Text(
            words.portfolioNotForMe,
            style: PortfolioText.tag.copyWith(
              color: AppColor.slate,
              fontWeight: FontWeight.w700,
            ),
          ),
        ],
        CellKind.paid || CellKind.none => [paid],
      },
    ];
  }
}
