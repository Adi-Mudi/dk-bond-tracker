import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/share_content.dart';
import 'package:app/l10n/app_localizations.dart';

/// The picture another person gets. It has the same size on every phone, so
/// the letters do not follow the text size of this one.
class SharePicture extends StatelessWidget {
  const SharePicture(this.content, {super.key});

  static const double width = 380;

  final ShareContent content;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return MediaQuery.withNoTextScaling(
      child: Container(
        width: width,
        padding: const EdgeInsets.all(AppSpace.m),
        color: AppColor.surface,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          spacing: AppSpace.s,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  words.appName,
                  style: AppText.button.copyWith(
                    color: AppColor.accent,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                Text(
                  content.day,
                  style: AppText.caption.copyWith(color: AppColor.slate),
                ),
              ],
            ),
            content.company == words.companyMissing
                ? Text(content.company, style: AppText.heading)
                : CompanyName(content.company, style: AppText.heading),
            if (content.companyTyped) Text(words.typedBySender, style: _quiet),
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: IsinTag(content.isin),
            ),
            for (final risk in content.risks)
              MessageBox.rows(
                tone: risk.high ? MessageTone.danger : MessageTone.caution,
                title: risk.title,
                rows: risk.rows,
              ),
            for (final fact in content.facts) _FactRow(fact),
            if (content.brokers.isNotEmpty) ...[
              const Divider(color: AppColor.hairline, height: 1),
              _Pair(
                Text(words.brokerColumn, style: _quiet),
                Text(words.expectedYieldRow, style: _quiet),
              ),
              for (final (broker, rate) in content.brokers)
                _Pair(
                  Text(broker, style: _strong),
                  Text(rate, style: _strong.copyWith(color: AppColor.success)),
                ),
            ],
            const Divider(color: AppColor.hairline, height: 1),
            Text(words.factsCanChange, style: _quiet),
            Text(
              words.getTheApp(appAddress),
              style: AppText.caption.copyWith(fontWeight: FontWeight.w600),
            ),
          ],
        ),
      ),
    );
  }
}

final _quiet = AppText.caption.copyWith(color: AppColor.slate);
final _strong = AppText.help.copyWith(fontWeight: FontWeight.w600);

class _Pair extends StatelessWidget {
  const _Pair(this.name, this.value);

  final Widget name;
  final Widget value;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: AppSpace.s,
      children: [
        Expanded(child: name),
        value,
      ],
    ),
  );
}

class _FactRow extends StatelessWidget {
  const _FactRow(this.fact);

  final SharedFact fact;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: AppSpace.s,
      children: [
        Expanded(
          flex: 2,
          child: Text(
            fact.name,
            style: AppText.help.copyWith(color: AppColor.slate),
          ),
        ),
        Expanded(
          flex: 3,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                [fact.value, ?fact.note].join(' · '),
                textAlign: TextAlign.end,
                style: fact.careful == null
                    ? _strong
                    : _strong.copyWith(color: AppColor.warning),
              ),
              if (fact.careful case final why?)
                Text(
                  why,
                  textAlign: TextAlign.end,
                  style: AppText.caption.copyWith(color: AppColor.warning),
                ),
              if (fact.typed)
                Text(AppLocalizations.of(context).typedBySender, style: _quiet),
            ],
          ),
        ),
      ],
    ),
  );
}
