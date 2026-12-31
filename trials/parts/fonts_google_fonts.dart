import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

Widget app(Widget home) => MaterialApp(
  theme: ThemeData(fontFamily: GoogleFonts.inter().fontFamily),
  home: home,
);
Widget row(int i) =>
    Text('Bond $i ₹98,765', style: GoogleFonts.jetBrainsMono());
Future<String> use(BuildContext context) async {
  final name = Theme.of(context).textTheme.bodyMedium!.fontFamily;
  await GoogleFonts.pendingFonts();
  return '$name';
}
