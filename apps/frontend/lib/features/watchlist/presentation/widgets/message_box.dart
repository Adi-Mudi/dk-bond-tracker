import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';

/// What a message under the facts means, by colour and sign.
enum MessageTone {
  danger(AppColor.error, AppColor.errorSoft, Icons.warning_amber_rounded),
  caution(AppColor.warning, AppColor.warningSoft, Icons.info_outline),
  good(AppColor.success, AppColor.successSoft, Icons.check),
  support(AppColor.accent, AppColor.accentSoft, Icons.add),
  news(AppColor.isin, AppColor.isinSoft, null),
  plain(AppColor.slate, AppColor.canvas, null);

  const MessageTone(this.color, this.background, this.sign);

  final Color color;
  final Color background;
  final IconData? sign;
}

class MessageBox extends StatelessWidget {
  const MessageBox({
    required this.tone,
    required this.title,
    required this.said,
    this.titleStyle = AppText.pill,
    this.child,
    this.below,
    super.key,
  });

  /// A title and rows of plain text; [company] is the name in one of them.
  MessageBox.rows({
    required this.tone,
    required this.title,
    List<String> rows = const [],
    String? company,
    super.key,
  }) : said = [title, ...rows].join('. '),
       titleStyle = AppText.pill,
       below = null,
       child = rows.isEmpty
           ? null
           : _Rows(rows, color: tone.color, company: company);

  final MessageTone tone;
  final String title;
  final TextStyle titleStyle;

  /// The whole box as one text for TalkBack.
  final String said;
  final Widget? child;

  /// Under the sign and the words, from the left edge of the box.
  final Widget? below;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    label: spoken(said),
    excludeSemantics: true,
    child: Container(
      margin: const EdgeInsets.only(top: AppSpace.s),
      padding: const EdgeInsets.all(AppSpace.s),
      decoration: BoxDecoration(
        color: tone.background,
        border: tone == MessageTone.danger
            ? Border.all(color: tone.color, width: 2)
            : tone == MessageTone.plain
            ? Border.all(color: AppColor.hairline)
            : Border.all(color: tone.color.withValues(alpha: 0.3)),
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: 10,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            spacing: AppSpace.xs,
            children: [
              if (tone != MessageTone.news)
                SizedBox(
                  width: AppSize.iconSmall,
                  child: tone.sign == null
                      ? null
                      : Icon(
                          tone.sign,
                          size: AppSize.iconSmall,
                          color: tone.color,
                        ),
                ),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  spacing: AppSpace.xxs,
                  children: [
                    IsinText(
                      title,
                      style: titleStyle.copyWith(
                        color: tone.color,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    ?child,
                  ],
                ),
              ),
            ],
          ),
          ?below,
        ],
      ),
    ),
  );
}

class _Rows extends StatelessWidget {
  const _Rows(this.rows, {required this.color, this.company});

  final List<String> rows;
  final Color color;
  final String? company;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    spacing: AppSpace.xxs,
    children: [
      for (final row in rows)
        if (hasIsinForm(row))
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: IsinTag(row),
          )
        else if (company case final name? when row.contains(name))
          CompanyText(
            row,
            name: name,
            style: AppText.help.copyWith(color: color),
          )
        else
          IsinText(row, style: AppText.help.copyWith(color: color)),
    ],
  );
}
