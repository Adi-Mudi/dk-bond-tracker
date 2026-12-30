import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class Rows extends Notifier<List<String>> {
  @override
  List<String> build() => [for (var i = 0; i < 1000; i++) 'Bond $i'];
  void change(int i, String to) => state = [...state]..[i] = to;
}

final rows = NotifierProvider<Rows, List<String>>(Rows.new);
Widget app(Widget home) => ProviderScope(child: MaterialApp(home: home));
Widget row(int i) =>
    Consumer(builder: (_, ref, _) => Text(ref.watch(rows.select((r) => r[i]))));
Future<String> use(BuildContext context) async {
  final box = ProviderScope.containerOf(context, listen: false);
  for (var i = 0; i < 100; i++) {
    box.read(rows.notifier).change(i, 'Changed $i');
  }
  await WidgetsBinding.instance.endOfFrame;
  return box.read(rows)[99];
}
