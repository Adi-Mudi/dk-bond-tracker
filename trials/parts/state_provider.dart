import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

class Rows extends ChangeNotifier {
  List<String> all = [for (var i = 0; i < 1000; i++) 'Bond $i'];
  void change(int i, String to) {
    all = [...all]..[i] = to;
    notifyListeners();
  }
}

Widget app(Widget home) => ChangeNotifierProvider(
  create: (_) => Rows(),
  child: MaterialApp(home: home),
);
Widget row(int i) => Builder(
  builder: (context) => Text(context.select<Rows, String>((r) => r.all[i])),
);
Future<String> use(BuildContext context) async {
  final rows = context.read<Rows>();
  for (var i = 0; i < 100; i++) {
    rows.change(i, 'Changed $i');
  }
  await WidgetsBinding.instance.endOfFrame;
  return rows.all[99];
}
