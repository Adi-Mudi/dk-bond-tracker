import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

/// How every company name looks, on every page: the blue of the ISIN (FE-D-52).
const _look = TextStyle(color: AppColor.isin, fontWeight: FontWeight.w600);

/// The look inside a sentence or a box.
final companyStyle = _look.copyWith(backgroundColor: AppColor.isinSoft);

/// A company name that stands alone; a long one wraps.
class CompanyName extends StatelessWidget {
  const CompanyName(this.name, {required this.style, super.key});

  final String name;

  /// Gives the size of the letters.
  final TextStyle style;

  @override
  Widget build(BuildContext context) => Align(
    alignment: AlignmentDirectional.centerStart,
    heightFactor: 1,
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: AppSpace.s, vertical: 3),
      decoration: BoxDecoration(
        color: AppColor.isinSoft,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(name, style: style.merge(_look)),
    ),
  );
}

/// A sentence with a company name in it; the rest keeps [style].
class CompanyText extends StatelessWidget {
  const CompanyText(
    this.text, {
    required this.name,
    required this.style,
    super.key,
  });

  final String text;
  final String name;
  final TextStyle style;

  @override
  Widget build(BuildContext context) {
    final at = text.indexOf(name);
    if (at < 0) return Text(text, style: style);
    final after = text.substring(at + name.length);
    return Text.rich(
      TextSpan(
        children: [
          if (at > 0) TextSpan(text: text.substring(0, at)),
          TextSpan(text: name, style: companyStyle),
          if (after.isNotEmpty) TextSpan(text: after),
        ],
      ),
      style: style,
    );
  }
}
