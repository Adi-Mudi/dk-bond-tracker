import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

Widget app(Widget home) => MaterialApp.router(
  routerConfig: GoRouter(
    routes: [
      GoRoute(
        path: '/',
        builder: (_, _) => home,
        routes: [
          GoRoute(
            path: 'detail/:id',
            builder: (_, state) =>
                Scaffold(body: Text('Detail ${state.pathParameters['id']}')),
          ),
        ],
      ),
    ],
  ),
);
Widget row(int i) => Text('Bond $i');
Future<String> use(BuildContext context) async {
  final router = GoRouter.of(context);
  for (var i = 0; i < 10; i++) {
    final back = router.push<void>('/detail/$i');
    await Future<void>.delayed(const Duration(milliseconds: 400));
    router.pop();
    await back;
  }
  return router.routerDelegate.currentConfiguration.uri.path;
}
