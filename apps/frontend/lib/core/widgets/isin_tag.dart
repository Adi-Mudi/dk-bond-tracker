import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/page_look.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/l10n/app_localizations.dart';

/// How every ISIN looks, on every page (FE-D-35).
const isinStyle = TextStyle(
  color: AppColor.isin,
  fontWeight: FontWeight.w700,
  fontFeatures: clearSigns,
);

class IsinTag extends StatelessWidget {
  const IsinTag(this.isin, {this.isDim = false, super.key});

  final String isin;

  /// On the grey card of a bond that is over.
  final bool isDim;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: AppSpace.s, vertical: 3),
    decoration: BoxDecoration(
      color: isDim ? dimTag : AppColor.isinSoft,
      borderRadius: BorderRadius.circular(6),
    ),
    child: Text(
      isin,
      style: AppText.pill
          .merge(isinStyle)
          .copyWith(color: isDim ? AppColor.slate : null),
    ),
  );
}

/// An ISIN with the sign that copies it, and the one that shares its bond.
class IsinRow extends ReadingWidget {
  const IsinRow(
    this.isin, {
    this.onShare,
    this.shareName,
    this.isDim = false,
    super.key,
  });

  final String isin;
  final VoidCallback? onShare;

  /// Read aloud: the share sign.
  final String? shareName;
  final bool isDim;

  Future<void> _copy(StateReader ref, AppLocalizations words) async {
    final toast = ref.read(toastProvider.notifier);
    await Clipboard.setData(ClipboardData(text: isin));
    toast.show(words.isinCopied(isin), about: isin);
  }

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final copied = ref.watch(
      toastProvider.select((toast) => toast?.about == isin),
    );
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(child: IsinTag(isin, isDim: isDim)),
        _Sign(
          words.copyIsin(isin),
          copied ? Icons.check : Icons.copy_outlined,
          color: copied ? AppColor.success : AppColor.accent,
          onTap: () => _copy(ref, words).ignore(),
        ),
        if (onShare case final share?)
          _Sign(shareName!, Icons.share_outlined, onTap: share),
      ],
    );
  }
}

class _Sign extends StatelessWidget {
  const _Sign(
    this.name,
    this.icon, {
    required this.onTap,
    this.color = AppColor.accent,
  });

  final String name;
  final IconData icon;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => IconButton(
    tooltip: name,
    onPressed: onTap,
    iconSize: AppSize.icon,
    color: color,
    padding: EdgeInsets.zero,
    constraints: const BoxConstraints.tightFor(
      width: AppSize.touch,
      height: AppSize.touch,
    ),
    icon: Icon(icon),
  );
}

/// A sentence; an ISIN in it has the look of every ISIN.
class IsinText extends StatelessWidget {
  const IsinText(this.text, {required this.style, super.key});

  static final _isin = RegExp(r'\bIN[A-Z0-9]{9}[0-9]\b');

  final String text;
  final TextStyle style;

  @override
  Widget build(BuildContext context) {
    if (!_isin.hasMatch(text)) return Text(text, style: style);
    final parts = <TextSpan>[];
    text.splitMapJoin(
      _isin,
      onMatch: (found) {
        parts.add(
          TextSpan(
            text: found[0],
            style: isinStyle.copyWith(backgroundColor: AppColor.isinSoft),
          ),
        );
        return '';
      },
      onNonMatch: (between) {
        if (between.isNotEmpty) parts.add(TextSpan(text: between));
        return '';
      },
    );
    return Text.rich(TextSpan(children: parts), style: style);
  }
}
