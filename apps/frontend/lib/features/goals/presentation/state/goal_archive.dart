import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/goals/data/repositories/goals_store.dart';
import 'package:app/features/goals/presentation/state/goals_place.dart';
import 'package:app/features/goals/presentation/state/goals_reading.dart';
import 'package:app/l10n/app_localizations.dart';

/// Archive goal happens at once; Undo brings the goal back. The state is true
/// while one of them runs.
class GoalArchive extends Store<bool> {
  @override
  bool build() => false;

  Future<void> archive(String id, AppLocalizations words) => _run(() async {
    final key = ref.read(goalKeyProvider)();
    final done = await ref.read(goalsRepositoryProvider).archive(id, key: key);
    if (!ref.mounted) return;
    final toast = ref.read(toastProvider.notifier);
    if (!done) {
      toast.show(words.goalNotArchived);
      // It can be archived or gone already. Without an answer it stays as shown.
      final page = ref.read(goalPageProvider.notifier);
      await page.read();
      if (ref.mounted && ref.read(goalPageProvider).failed) page.dismiss();
      return;
    }
    await ref.read(goalListProvider.notifier).read();
    if (!ref.mounted) return;
    ref.read(goalsPlaceProvider.notifier).start();
    toast.show(
      words.goalArchived,
      undo: () => _restore(id, words, ref.read(goalKeyProvider)()).ignore(),
    );
  });

  Future<void> _restore(String id, AppLocalizations words, String key) =>
      _run(() async {
        final store = ref.read(goalsRepositoryProvider);
        final done = await store.restore(id, key: key);
        if (!ref.mounted) return;
        final toast = ref.read(toastProvider.notifier);
        if (!done) {
          return toast.show(
            words.goalNotBack,
            undo: () => _restore(id, words, key).ignore(),
          );
        }
        // The owner can have opened the goal before the tap on Undo.
        final place = ref.read(goalsPlaceProvider);
        await Future.wait([
          ref.read(goalListProvider.notifier).read(),
          if (place.goalId == id) ref.read(goalPageProvider.notifier).read(),
        ]);
        toast.show(words.goalBack);
      });

  Future<void> _run(Future<void> Function() action) async {
    if (state) return;
    state = true;
    await action();
    if (ref.mounted) state = false;
  }
}

final goalArchiveProvider = StoreProvider<GoalArchive, bool>(GoalArchive.new);
