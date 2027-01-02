// A program of its own for feat118_engine_certificate_test.dart: only here the
// list of trusted certificates of this computer can be another one. It asks the
// given port by the list, and by the way of the app, which trusts one other file.
import 'dart:io';

import 'package:app/core/network/web_client.dart';

Future<void> main(List<String> given) async {
  final address = engineAddress(int.parse(given[0]), '/health');
  final byTheList = HttpClient();
  final answer = await (await byTheList.getUrl(address)).close();
  await answer.drain<void>();
  byTheList.close();
  stdout.writeln('the list: ${answer.statusCode}');
  final line = EngineLine()..trust(File(given[1]).readAsBytesSync());
  try {
    stdout.writeln('the app: ${(await line.get(address)).statusCode}');
  } on ClientException {
    stdout.writeln('the app: refused');
  }
  line.close();
}
