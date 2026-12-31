import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/later_button.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/l10n/app_localizations.dart';

/// NSE did not answer the last Sync: of which day the liquidity is (FE-D-53).
class NseSilentBox extends StatelessWidget {
  const NseSilentBox(this.latest, {super.key});

  /// The newest day with trading data; null when there is none yet.
  final DateTime? latest;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final title = switch (latest) {
      final day? => words.nseSilent(shortDayWords(day)),
      null => words.nseSilentNoData,
    };
    return MessageBox(
      tone: MessageTone.caution,
      title: title,
      titleStyle: AppText.message,
      said: '$title ${words.report}, ${words.comingSoon}',
      below: LaterButton(words.report),
    );
  }
}
