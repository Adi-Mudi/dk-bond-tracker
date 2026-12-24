import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/presentation/state/live_isin.dart';
import 'package:app/l10n/app_localizations.dart';

class IsinCounter extends StatelessWidget {
  const IsinCounter(this.live, {super.key});

  final LiveIsin live;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final color = switch (live) {
      LiveIsin(fits: true) => AppColor.success,
      LiveIsin(wrong: true) => AppColor.warning,
      _ => AppColor.slate,
    };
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
          if (live.wrong)
            Icon(Icons.warning_amber, size: AppSize.iconSmall, color: color),
          Flexible(
            child: Text(
              live.wrong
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
