/// The full months until [end], and all days until then; both 0 after it.
({int months, int days}) timeLeft(DateTime end, DateTime today) {
  if (end.isBefore(today)) return (months: 0, days: 0);
  final months = (end.year - today.year) * 12 + end.month - today.month;
  return (
    months: end.day < today.day ? months - 1 : months,
    days: end.difference(today).inDays,
  );
}
