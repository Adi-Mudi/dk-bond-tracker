/// The app lock as the engine keeps it.
class LockSetting {
  const LockSetting({required this.isOn, this.pausedUntil});

  /// Also true while it is paused.
  final bool isOn;
  final DateTime? pausedUntil;

  /// The app asks at each start and each return.
  bool get asks => isOn && pausedUntil == null;
}

const _longest = 24 * 60;

/// The hours and minutes that the owner typed, in minutes; null when they make no pause.
int? pauseMinutes(String hours, String minutes) {
  final more = int.tryParse(minutes) ?? 0;
  final all = (int.tryParse(hours) ?? 0) * 60 + more;
  return all >= 1 && all <= _longest && more < 60 ? all : null;
}
