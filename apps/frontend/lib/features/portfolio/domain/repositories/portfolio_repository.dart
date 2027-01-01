import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';

/// Thrown by every reading call that got no proper answer.
class PortfolioFault implements Exception {
  const PortfolioFault();
}

sealed class RefreshOutcome {
  const RefreshOutcome();
}

class Refreshed extends RefreshOutcome {
  const Refreshed({required this.changed});

  final bool changed;
}

class RefreshTooEarly extends RefreshOutcome {
  const RefreshTooEarly(this.seconds);

  final int seconds;
}

class RefreshFailed extends RefreshOutcome {
  const RefreshFailed();
}

/// The bonds the owner bought, with their payouts. Every number comes from
/// here; the pages only add up what they show.
abstract interface class PortfolioRepository {
  /// All bonds: Danger, Maturing, On-going, Matured.
  Future<List<HeldBond>> holdings();
  Future<BondPage> bond(String id);
  Future<CashflowYear> cashflow(int year);

  /// [month] is its first day.
  Future<PaymentMonth> payment(String bondId, DateTime month);

  /// Goals that are not archived and not completed.
  Future<List<OpenGoal>> openGoals();

  /// The name of one form; a repeat with the same name stores nothing twice.
  String newKey();

  /// The calls that store give true when it is stored, and never throw.
  Future<bool> save(
    String bondId,
    DateTime month,
    PaymentEntry entry, {
    required String key,
  });
  Future<bool> linkGoal(String bondId, String goalId, {required String key});

  /// Asks the websites for the facts of this bond.
  Future<RefreshOutcome> refresh(String bondId);
}
