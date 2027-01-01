// The measure of the contrast itself: it finds what is too pale, also where the
// rule of Flutter does not look.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../contrast.dart';
import 'goals_host.dart' show loadFonts;

void main() {
  setUpAll(loadFonts);

  testWidgets('FEAT060 TC53 a pale text, a pale part and a pale sign', (
    tester,
  ) async {
    const pale = Color(0xFF999999);
    const grey = Color(0xFF767676);
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          backgroundColor: Colors.white,
          body: MergeSemantics(
            child: Column(
              children: [
                Text(
                  'dark enough',
                  style: TextStyle(fontFamily: 'Inter', color: grey),
                ),
                Text(
                  'too pale',
                  style: TextStyle(fontFamily: 'Inter', color: pale),
                ),
                Text.rich(
                  TextSpan(
                    text: 'black ',
                    style: TextStyle(fontFamily: 'Inter', color: Colors.black),
                    children: [
                      TextSpan(
                        text: 'part',
                        style: TextStyle(fontFamily: 'Inter', color: pale),
                      ),
                    ],
                  ),
                ),
                Icon(Icons.circle, color: grey),
                Icon(Icons.circle, color: Color(0xFFCCCCCC)),
              ],
            ),
          ),
        ),
      ),
    );
    final found = await tooPale(tester);
    expect(found, hasLength(3));
    expect(found.first, '"too pale" 2.85: ff999999 on ffffffff');
    expect(found[1], contains('"part" 2.85'));
    expect(found.last, endsWith('ffcccccc on ffffffff'));
  });

  testWidgets('FEAT060 TC53 a button without a name is found', (tester) async {
    Future<void> show(String? name) => tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: IconButton(
            tooltip: name,
            onPressed: () {},
            icon: const Icon(Icons.add),
          ),
        ),
      ),
    );
    final sound = tester.ensureSemantics();
    await show('New goal');
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await show(null);
    await expectLater(tester, doesNotMeetGuideline(labeledTapTargetGuideline));
    sound.dispose();
  });
}
