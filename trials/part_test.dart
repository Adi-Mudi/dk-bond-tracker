// The tests and the tools of a developer work with this part: a widget test, a run on the device, a picture of it,
// a stop of the debugger and a list of the profiler (kit, Adding a Library, 12.3).
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trial/part.dart' as trial;

void main() {
  testWidgets('a widget test draws a page with this part', (tester) async {
    await tester.pumpWidget(
      trial.app(
        Scaffold(body: ListView(children: [trial.row(1), trial.row(2)])),
      ),
    );
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(Text), findsNWidgets(2));
  });
}
