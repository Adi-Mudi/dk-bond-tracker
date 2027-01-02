import 'package:flutter/foundation.dart';

import 'package:app/core/utils/state.dart';
import 'package:app/features/goals/data/repositories/goals_store.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';
import 'package:app/features/goals/domain/usecases/goal_order.dart';
import 'package:app/features/goals/presentation/state/goals_place.dart';

/// The time of the phone; a test gives its own.
final goalsClockProvider = SharedProvider<DateTime Function()>(
  (ref) => DateTime.now,
);

/// What a page shows: [value] is null until the first answer.
@immutable
class Loaded<T> {
  const Loaded({this.value, this.failed = false, this.isDismissed = false});

  final T? value;
  final bool failed;

  /// The error was sent away and there is no value yet.
  final bool isDismissed;
}

abstract class Reading<T> extends Store<Loaded<T>> {
  int _turn = 0;

  @override
  Loaded<T> build() => Loaded<T>();

  Future<T?> ask();

  /// The old values stay until the new ones are there. Only the last call counts.
  Future<void> read() async {
    final turn = ++_turn;
    state = Loaded(value: state.value);
    try {
      final value = await ask();
      if (!ref.mounted || turn != _turn) return;
      value == null ? gone() : state = Loaded(value: value);
    } on GoalsFault {
      if (!ref.mounted || turn != _turn) return;
      state = Loaded(value: state.value, failed: true);
    }
  }

  void gone() {}

  /// The last known values come back.
  void dismiss() =>
      state = Loaded(value: state.value, isDismissed: state.value == null);
}

class GoalList extends Reading<List<Goal>> {
  @override
  Future<List<Goal>> ask() async =>
      inOrder(await ref.read(goalsRepositoryProvider).goals());
}

final goalListProvider = StoreProvider<GoalList, Loaded<List<Goal>>>(
  GoalList.new,
);

class GoalPage extends Reading<GoalDetail> {
  String _id = '';

  void open(String id) {
    _id = id;
    state = const Loaded();
    read().ignore();
  }

  @override
  Future<GoalDetail?> ask() => ref.read(goalsRepositoryProvider).goal(_id);

  /// The goal is not stored any more: back to the list.
  @override
  void gone() {
    ref.read(goalsPlaceProvider.notifier).list();
    ref.read(goalListProvider.notifier).read().ignore();
  }
}

final goalPageProvider = StoreProvider<GoalPage, Loaded<GoalDetail>>(
  GoalPage.new,
);
