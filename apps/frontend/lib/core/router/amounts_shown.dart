import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/router/app_router.dart';
import 'package:app/core/utils/state.dart';

/// The choice of the eye in the settings of the engine.
class EyeMemory {
  const EyeMemory(this._api);

  final EngineApi _api;

  /// Whether this start of the app begins with hidden amounts.
  Future<bool> read() async {
    final prefs = (await _api.getPrefs()).value;
    return prefs.hideAmounts || prefs.startupHideAmounts;
  }

  /// False when the engine did not store it.
  Future<bool> store({required bool hidden}) async {
    try {
      await _api.updatePrefs(body: UpdatePrefsRequest(hideAmounts: hidden));
      return true;
    } on ApiFailure {
      return false;
    }
  }
}

/// main.dart gives it, like the engine. Without one the eye works too, but only
/// until the app is closed.
final eyeMemoryProvider = SharedProvider<EyeMemory?>((ref) => null);

final _hiddenAtStart = LoadedProvider.autoDispose<bool?>(
  (ref) async => ref.watch(eyeMemoryProvider)?.read(),
  retry: (_, _) => null,
);

/// Stores the choice of the owner, one after the other. The state is true from
/// the first tap on: then the stored choice comes too late.
class _Choice extends Store<bool> {
  bool? _waiting;
  bool _isStoring = false;

  @override
  bool build() => false;

  Future<void> keep({required bool hidden}) async {
    state = true;
    _waiting = hidden;
    if (_isStoring) return;
    _isStoring = true;
    while (_waiting != null) {
      final now = _waiting!;
      _waiting = null;
      // When it fails, the eye still works and the next tap stores.
      await ref.read(eyeMemoryProvider)?.store(hidden: now);
      if (!ref.mounted) return;
    }
    _isStoring = false;
  }
}

final _choiceProvider = StoreProvider<_Choice, bool>(_Choice.new);

/// The eye over the settings of the engine. Until the stored choice is known,
/// the amounts stay hidden, so that none shows against the owner's will.
class StoredEye implements Eye {
  const StoredEye();

  @override
  void follow(StateReader ref) => ref.listen(_hiddenAtStart, (_, answer) {
    final hidden = answer.value;
    if (hidden == null || ref.read(_choiceProvider)) return;
    ref.read(frameProvider.notifier).hideAmounts(hidden: hidden);
  });

  @override
  void tap(StateReader ref) {
    ref.read(frameProvider.notifier).toggleAmounts();
    ref
        .read(_choiceProvider.notifier)
        .keep(hidden: ref.read(frameProvider).amountsHidden)
        .ignore();
  }
}
