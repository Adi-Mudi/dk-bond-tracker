import 'package:app/core/utils/state.dart';

const _india = Duration(hours: 5, minutes: 30);

/// The day it is in India now, without a time.
final todayProvider = SharedProvider<DateTime Function()>(
  (ref) => () {
    final now = DateTime.timestamp().add(_india);
    return DateTime.utc(now.year, now.month, now.day);
  },
);
