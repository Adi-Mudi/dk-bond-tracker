import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';

/// Today in India; it changes at midnight there, also while the form is open.
class IndiaDay extends Notifier<DateTime> {
  Timer? _midnight;

  @override
  DateTime build() {
    ref.onDispose(() => _midnight?.cancel());
    return _today();
  }

  DateTime _today() {
    final now = ref.read(nowProvider)();
    final today = indiaDay(now);
    final next = today.add(const Duration(days: 1)).subtract(indiaTime);
    _midnight?.cancel();
    _midnight = Timer(next.difference(now), () => state = _today());
    return today;
  }
}

final indiaDayProvider = NotifierProvider<IndiaDay, DateTime>(IndiaDay.new);
