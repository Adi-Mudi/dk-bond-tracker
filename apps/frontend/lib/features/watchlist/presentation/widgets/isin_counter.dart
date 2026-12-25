import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/state/live_isin.dart';
import 'package:app/l10n/app_localizations.dart';

class IsinCounter extends StatelessWidget {
  const IsinCounter(this.live, {required this.known, super.key});

  final LiveIsin live;
  final bool known;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final doubtful = live.wrong && !known;
    final color = live.fits
        ? AppColor.success
        : doubtful
        ? AppColor.warning
        : AppColor.slate;
    return Semantics(
      liveRegion: live.fits,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        spacing: AppSpace.xs,
        children: [
          if (live.fits)
            Icon(
              Icons.check_circle,
              size: AppSize.iconSmall,
              color: color,
              semanticLabel: words.isinFits,
            ),
          if (doubtful)
            Icon(Icons.warning_amber, size: AppSize.iconSmall, color: color),
          Flexible(
            child: Text(
              doubtful
                  ? words.isinCountWrong(live.count, isinLength)
                  : words.isinCount(live.count, isinLength),
              style: AppText.caption.copyWith(color: color),
            ),
          ),
        ],
      ),
    );
  }
}
