/// Everything of a list that the engine gives in pages.
Future<List<T>> allPages<T>(
  Future<({List<T> items, String? next})> Function(String? cursor) ask,
) async {
  final all = <T>[];
  final asked = <String>{};
  String? cursor;
  do {
    final page = await ask(cursor);
    all.addAll(page.items);
    cursor = page.next;
    // The same cursor twice would never end.
  } while (cursor != null && asked.add(cursor));
  return all;
}
