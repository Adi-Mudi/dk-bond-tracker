import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/l10n/app_localizations.dart';

/// Grey bars in the places of a card of the list.
class LoadingGoals extends StatelessWidget {
  const LoadingGoals({super.key});

  @override
  Widget build(BuildContext context) => _Spoken(
    children: [for (var card = 0; card < 4; card++) const _LoadingCard()],
  );
}

/// The same for the goal page: its card, the table and the linked bonds.
class LoadingGoal extends StatelessWidget {
  const LoadingGoal({super.key});

  @override
  Widget build(BuildContext context) => _Spoken(
    children: [
      const _LoadingCard(),
      AppCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const _Bar(130),
            for (var row = 0; row < 6; row++) ...[
              const Divider(height: 1),
              Row(
                spacing: AppSpace.s,
                children: List.filled(5, const Expanded(child: _Bar(null))),
              ),
            ],
          ],
        ),
      ),
      AppCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const _Bar(110),
            for (var bond = 0; bond < 2; bond++)
              Container(
                margin: const EdgeInsets.only(top: AppSpace.s),
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: AppSpace.xs,
                ),
                decoration: BoxDecoration(
                  color: AppColor.canvas,
                  borderRadius: BorderRadius.circular(AppRadius.button),
                ),
                child: const Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [_Pair(140, 70), _Bar(100)],
                ),
              ),
          ],
        ),
      ),
    ],
  );
}

class _Spoken extends StatelessWidget {
  const _Spoken({required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Semantics(
    label: AppLocalizations.of(context).goalLoading,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppCard.gap,
      children: children,
    ),
  );
}

class _LoadingCard extends StatelessWidget {
  const _LoadingCard();

  @override
  Widget build(BuildContext context) => const AppCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _Pair(170, 72, high: true),
        _Bar(120),
        _Pair(100, 90),
        _Bar(null, height: 7),
        Divider(height: 1),
        _Pair(110, 20),
      ],
    ),
  );
}

class _Pair extends StatelessWidget {
  const _Pair(this.left, this.right, {this.high = false});

  final double left;
  final double right;
  final bool high;

  @override
  Widget build(BuildContext context) => Row(
    mainAxisAlignment: MainAxisAlignment.spaceBetween,
    children: [
      _Bar(left, height: high ? 19 : 15),
      _Bar(right, height: high ? 24 : 15, round: high),
    ],
  );
}

class _Bar extends StatelessWidget {
  const _Bar(this.width, {this.height = 15, this.round = false});

  /// Null fills the row.
  final double? width;
  final double height;
  final bool round;

  @override
  Widget build(BuildContext context) => Container(
    width: width,
    height: height,
    margin: const EdgeInsets.symmetric(vertical: 9),
    decoration: BoxDecoration(
      color: AppColor.cardBand,
      borderRadius: BorderRadius.circular(round ? 12 : 6),
    ),
  );
}
