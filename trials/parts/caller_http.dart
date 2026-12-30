import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

Future<HttpServer> _server() async {
  final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
  server.listen((asked) async {
    final body = await utf8.decodeStream(asked);
    asked.response.headers.contentType = ContentType.json;
    asked.response.write(jsonEncode({"key": asked.headers.value("X-Key"), "size": body.length}));
    await asked.response.close();
  });
  return server;
}

Widget app(Widget home) => MaterialApp(home: home);
Widget row(int i) => Text('Bond $i');
Future<String> use(BuildContext _) async {
  final server = await _server();
  final client = http.Client();
  var said = '';
  for (var i = 0; i < 50; i++) {
    final answer = await client
        .post(
          Uri.http('127.0.0.1:${server.port}', '/bonds'),
          headers: {'X-Key': 'k', 'Content-Type': 'application/json'},
          body: jsonEncode({'isin': 'INE000X07011', 'note': 'n' * 2000}),
        )
        .timeout(const Duration(seconds: 5));
    said = answer.body;
  }
  client.close();
  await server.close();
  return said;
}
