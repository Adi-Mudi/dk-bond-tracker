import 'package:auto_route/auto_route.dart';
import 'package:flutter/material.dart';

Widget app(Widget home) => MaterialApp.router(
  routerConfig: RootStackRouter.build(
    routes: [
      NamedRouteDef(
        name: 'home',
        path: '/',
        initial: true,
        builder: (_, _) => home,
      ),
      NamedRouteDef(
        name: 'detail',
        path: '/detail/:id',
        builder: (_, data) =>
            Scaffold(body: Text('Detail ${data.params.getString('id')}')),
      ),
    ],
  ).config(),
);
Widget row(int i) => Text('Bond $i');
Future<String> use(BuildContext context) async {
  final router = AutoRouter.of(context);
  for (var i = 0; i < 10; i++) {
    final back = router.push(NamedRoute('detail', params: {'id': '$i'}));
    await Future<void>.delayed(const Duration(milliseconds: 400));
    await router.maybePop();
    await back;
  }
  return router.currentPath;
}
