import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

/// Closes the app; what it only held in its memory is gone.
Future<void> closeApp(WidgetTester tester) async {
  await tester.pumpWidget(const SizedBox());
  await tester.pumpAndSettle();
}
