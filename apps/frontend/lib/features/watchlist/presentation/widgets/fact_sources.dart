import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/fact_source.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_editor.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/info_window.dart';
import 'package:app/features/watchlist/presentation/widgets/name_and_value.dart';
import 'package:app/l10n/app_localizations.dart';

const _names = {
  'acuite': 'Acuité',
  'bondcentral': 'Bond Central',
  'bse': 'BSE',
  'care': 'CARE',
  'cdsl': 'CDSL',
  'crisil': 'CRISIL',
  'ezbond': 'EZBond',
  'goldenpi': 'GoldenPi',
  'grip': 'Grip',
  'icra': 'ICRA',
  'indiabondinfo': 'NSDL India Bond Info',
  'indiabonds': 'India Bonds',
  'indiaRatings': 'India Ratings',
  'nsdl': 'NSDL',
  'nse': 'NSE',
  'rbi': 'RBI',
  'sebi': 'SEBI',
};

String websiteName(String code) => _names[code] ?? code;

/// The line of Details that opens the list of the websites.
class FactSourcesLine extends StatelessWidget {
  const FactSourcesLine(this.site, this.own, {super.key});

  final BondFacts site;
  final OwnValues own;

  static bool isKnown(BondFacts site) =>
      site.sources.fetchedOn != null && site.sources.websites > 0;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      padding: const EdgeInsetsDirectional.only(start: 12, bottom: AppSpace.s),
      decoration: BoxDecoration(
        color: AppColor.canvas,
        border: Border.all(color: AppColor.hairline),
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          MoreRow(
            words.sourcesTitle,
            moreSpoken: words.moreSources,
            onMore: () => showInfoWindow(
              context,
              title: words.sourcesTitle,
              child: _Sources(site, own),
            ).ignore(),
          ),
          Text(
            words.sourcesLine(
              site.sources.websites,
              dayWords(site.sources.fetchedOn!),
            ),
            style: AppText.caption.copyWith(color: AppColor.slate),
          ),
        ],
      ),
    );
  }
}

class _Sources extends StatelessWidget {
  const _Sources(this.site, this.own);

  final BondFacts site;
  final OwnValues own;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final sources = site.sources;
    final style = AppText.caption.copyWith(color: AppColor.slate);
    Widget row(String name, FactSource? source, [Fact? fact]) {
      final typed = fact != null && own.has(fact);
      final told = fact == null ? null : factText(words, fact, site);
      final notes = [
        if (typed && source != null && told != null)
          words.siteTells(websiteName(source.website), told),
        if (source != null && sources.isOlder(source))
          words.olderFrom(dayWords(source.day!)),
      ];
      return MergeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            NameAndValue(
              name,
              typed ? words.youTyped : websiteName(source!.website),
            ),
            for (final note in notes)
              Text(note, textAlign: TextAlign.end, style: style),
          ],
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        Text(words.lastFetched(dayWords(sources.fetchedOn!)), style: style),
        for (final fact in Fact.values)
          if (fact == Fact.rating && sources.ratings.isNotEmpty) ...[
            if (own.has(fact)) row(words.factRating, sources.facts[fact], fact),
            for (final (agency, source) in sources.ratings)
              row(words.ratingOf(words.agencyName(agency)), source),
          ] else if (own.has(fact) || sources.facts[fact] != null)
            row(words.factName(factLabels[fact]!)!, sources.facts[fact], fact),
        if (site.liquidity case final known? when known.daysKnown > 0)
          NameAndValue(words.liquidity, 'NSE'),
      ],
    );
  }
}
