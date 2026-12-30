import 'dart:convert';
import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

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
  final client = Dio(BaseOptions(receiveTimeout: const Duration(seconds: 5)));
  var said = '';
  for (var i = 0; i < 50; i++) {
    final answer = await client.post<Map<String, dynamic>>(
      'http://127.0.0.1:${server.port}/bonds',
      options: Options(headers: {'X-Key': 'k'}),
      data: {'isin': 'INE000X07011', 'note': 'n' * 2000},
    );
    said = '${answer.data}';
  }
  client.close();
  await server.close();
  return said;
}
