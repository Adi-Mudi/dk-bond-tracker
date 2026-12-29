import 'package:flutter/widgets.dart';

/// Rows of two stand below each other from here on.
bool largeLetters(BuildContext context) =>
    MediaQuery.textScalerOf(context).scale(1) > 1.3;
