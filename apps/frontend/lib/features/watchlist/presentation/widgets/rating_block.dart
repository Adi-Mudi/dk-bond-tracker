import 'package:flutter/material.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_messages.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/l10n/app_localizations.dart';

/// Rating and Rating Agency with everything that is said about them.
class RatingBlock extends StatelessWidget {
  const RatingBlock(
    this.facts, {
    required this.site,
    required this.words,
    this.own = false,
    this.changed = false,
    this.siteLine,
    this.change,
    this.better = false,
    this.onEditRating,
    this.onEditAgency,
    this.messages = true,
    this.open = false,
    this.empty = false,
    this.needed = const {},
    super.key,
  });

  /// The values that count; null before a Fetch.
  final BondFacts? facts;
  final BondFacts site;
  final AppLocalizations words;
  final bool own;

  /// The own rating is not the one of the websites.
  final bool changed;
  final Widget? siteLine;

  /// The rating before and now, under its own box.
  final Widget? change;

  /// The own grade is better than the one of the websites.
  final bool better;
  final VoidCallback? onEditRating;
  final VoidCallback? onEditAgency;
  final bool messages;

  /// Details shows the history without More.
  final bool open;

  /// No website told anything: the owner chooses.
  final bool empty;

  /// The boxes Save found empty.
  final Set<NeededBox> needed;

  String get _siteGrade => site.rating ?? words.unrated;

  @override
  Widget build(BuildContext context) {
    final risk = facts == null ? null : ratingRisk(facts!);
    final unrated = facts?.rating == null && (facts?.unrated ?? false);
    final unknown = risk == RiskSign.unknownRating ? words.ratingUnknown : null;
    final agency = switch (facts?.agency) {
      _ when unrated => words.noAgency,
      final known? => words.agencyName(known),
      null => unknown,
    };
    final markAgency =
        risk == RiskSign.unrated || (unknown != null && facts?.agency == null);
    final danger = facts != null && shownRatingInDanger(site);
    final ofSite = own ? ratingRisk(site) : null;
    final sign = risk ?? ofSite;
    final changedMark = changed ? BoxMark.notice : null;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        FactPair(
          FactBox(
            label: words.factRating,
            value: unrated ? words.unrated : facts?.rating ?? unknown,
            fetched: facts != null || empty,
            hint: empty ? words.choose : null,
            needed: needed.contains(NeededBox.rating),
            mark: risk?.mark ?? changedMark,
            alarm: danger,
            own: own,
            onEdit: onEditRating,
          ),
          FactBox(
            label: words.factAgency,
            value: agency,
            fetched: facts != null || empty,
            hint: empty ? words.choose : null,
            needed: needed.contains(NeededBox.agency),
            mark: (markAgency ? risk?.mark : null) ?? changedMark,
            alarm: danger,
            own: own,
            onEdit: onEditAgency,
          ),
          firstChange: change,
        ),
        ?siteLine,
        if (better)
          MessageBox.rows(
            tone: MessageTone.caution,
            title: words.betterRating(facts!.rating!, _siteGrade),
            rows: [words.betterRatingHelp(_siteGrade)],
          ),
        RiskNote(sign, switch (sign) {
          RiskSign.unrated => words.unratedNote,
          RiskSign.lowRating => words.lowRatingNote,
          _ when own => words.noWebsiteRating,
          _ => words.ratingUnknownNote,
        }),
        if (facts != null && messages)
          RatingMessages(site, support: hasExtraSupport(facts!), open: open),
      ],
    );
  }
}
