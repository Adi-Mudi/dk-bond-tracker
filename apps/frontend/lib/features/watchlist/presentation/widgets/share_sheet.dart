import 'dart:async';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/sheet_header.dart';
import 'package:app/features/watchlist/data/repositories/phone_share.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/features/watchlist/presentation/widgets/share_content.dart';
import 'package:app/features/watchlist/presentation/widgets/share_picture.dart';
import 'package:app/l10n/app_localizations.dart';

/// Shows a watched bond as another person gets it; nothing leaves the phone
/// before the button is tapped (FEAT-245).
Future<void> showShareSheet(BuildContext context, String bondId) =>
    showModalBottomSheet<void>(
      context: context,
      useRootNavigator: true,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: AppColor.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(AppRadius.sheet),
        ),
      ),
      builder: (_) => _ShareSheet(bondId),
    );

class _ShareSheet extends ConsumerStatefulWidget {
  const _ShareSheet(this.bondId);

  final String bondId;

  @override
  ConsumerState<_ShareSheet> createState() => _ShareSheetState();
}

class _ShareSheetState extends ConsumerState<_ShareSheet> {
  static const double _sharpness = 3;

  final _picture = GlobalKey();
  var _busy = false;
  var _failed = false;

  Future<void> _share(String text) async {
    setState(() {
      _busy = true;
      _failed = false;
    });
    final send = ref.read(phoneShareProvider);
    final paper =
        _picture.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    final image = await paper.toImage(pixelRatio: _sharpness);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    image.dispose();
    final sent = bytes != null && await send(bytes.buffer.asUint8List(), text);
    if (!mounted) return;
    if (sent) return Navigator.pop(context);
    setState(() {
      _busy = false;
      _failed = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final loaded = ref.watch(savedBondProvider(widget.bondId));
    final bond = loaded.value;
    final content = bond == null
        ? null
        : ShareContent(words, bond, ref.watch(indiaDayProvider));
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          SheetHeader(words.shareTitle),
          Flexible(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: AppSpace.m),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                spacing: AppSpace.s,
                children: [
                  Text(
                    words.shareHelp,
                    style: AppText.caption.copyWith(color: AppColor.slate),
                  ),
                  if (loaded.hasError)
                    ProblemStrip(
                      title: words.bondFailed,
                      text: words.loadFailedHelp,
                      onAgain: () =>
                          ref.invalidate(savedBondProvider(widget.bondId)),
                    )
                  else if (content == null)
                    const LoadingCards(count: 1)
                  else
                    DecoratedBox(
                      position: DecorationPosition.foreground,
                      decoration: BoxDecoration(
                        border: Border.all(color: AppColor.hairline),
                      ),
                      child: FittedBox(
                        fit: BoxFit.fitWidth,
                        child: RepaintBoundary(
                          key: _picture,
                          child: SharePicture(content),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(
              AppSpace.m,
              AppSpace.s,
              AppSpace.m,
              0,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (_failed)
                  Semantics(
                    liveRegion: true,
                    child: Text(
                      words.shareFailed,
                      style: AppText.caption.copyWith(color: AppColor.error),
                    ),
                  ),
                FilledButton(
                  onPressed: content == null || _busy
                      ? null
                      : () => _share(content.text(words)).ignore(),
                  child: Text(words.shareNow),
                ),
                TextButton(
                  style: TextButton.styleFrom(
                    foregroundColor: AppColor.accent,
                    minimumSize: const Size.square(AppSize.touch),
                  ),
                  onPressed: () => Navigator.pop(context),
                  child: Text(words.cancel, style: AppText.button),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
