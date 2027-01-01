import 'dart:math';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';

/// The store over the engine comes with its goal operations (contract 0.9.0).
/// Until then only a test gives one, and the app does not open these pages.
final goalsRepositoryProvider = SharedProvider<GoalsRepository>(
  (ref) => throw UnimplementedError('the goals of the engine come later'),
);

/// A new key for a write; a test gives its own.
final goalKeyProvider = SharedProvider<String Function()>(
  (ref) =>
      () => randomKey(Random.secure()),
);
