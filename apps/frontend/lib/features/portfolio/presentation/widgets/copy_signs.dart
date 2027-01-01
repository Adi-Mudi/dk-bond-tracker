import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_text_field.dart' show clearSigns;
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';

enum NameSize { card, sheet, matrix }

/// A company name or an ISIN in its blue box, with the sign that copies it.
class CopyTag extends ReadingWidget {
  const CopyTag.company(
    this.company,
    this.isin, {
    this.size = NameSize.card,
    this.isDim = false,
    super.key,
  }) : isName = true;

  const CopyTag.isin(
    this.isin, {
    this.size = NameSize.card,
    this.isDim = false,
    super.key,
  }) : company = '',
       isName = false;

  final String company;
  final String isin;
  final bool isName;
  final NameSize size;
  final bool isDim;

  TextStyle get _style => switch ((isName, size)) {
    (true, NameSize.card) => PortfolioText.strong,
    (true, _) => PortfolioText.chip,
    (false, NameSize.card) => PortfolioText.helpBold,
    (false, NameSize.sheet) => PortfolioText.tag,
    (false, NameSize.matrix) => PortfolioText.micro,
  };

  Future<void> _copy(StateReader ref, AppLocalizations words) async {
    final toast = ref.read(toastProvider.notifier);
    try {
      await Clipboard.setData(
        ClipboardData(text: isName ? '$company $isin' : isin),
      );
    } on PlatformException {
      toast.show(words.portfolioCopyFailed);
      return;
    }
    toast.show(
      isName ? words.portfolioBothCopied : words.portfolioIsinCopied,
      about: isin,
    );
  }

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(
          child: Container(
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpace.s,
              vertical: 3,
            ),
            decoration: BoxDecoration(
              color: isDim ? PortfolioColor.dimTag : AppColor.isinSoft,
              borderRadius: BorderRadius.circular(6),
            ),
            child: Text(
              isName ? company : isin,
              style: _style.copyWith(
                color: isDim ? AppColor.slate : AppColor.isin,
                fontWeight: isName ? FontWeight.w600 : FontWeight.w700,
                fontFeatures: isName ? null : clearSigns,
              ),
            ),
          ),
        ),
        Overhang(
          right: size == NameSize.matrix ? AppSpace.s : 0,
          child: IconButton(
            tooltip: isName ? words.portfolioCopyBoth : words.portfolioCopyIsin,
            onPressed: () => _copy(ref, words).ignore(),
            iconSize: 19,
            color: isDim ? AppColor.slate : AppColor.accent,
            padding: EdgeInsets.zero,
            style: IconButton.styleFrom(
              tapTargetSize: MaterialTapTargetSize.shrinkWrap,
            ),
            constraints: const BoxConstraints.tightFor(
              width: AppSize.touch,
              height: AppSize.touch,
            ),
            icon: const Icon(Icons.copy_outlined),
          ),
        ),
      ],
    );
  }
}

/// Takes less height than its child has, and [right] less width. A tap on the
/// part that stands out is found by the [OverhangHost] around it.
class Overhang extends SingleChildRenderObjectWidget {
  const Overhang({required super.child, this.right = 0, super.key});

  final double right;

  @override
  RenderObject createRenderObject(BuildContext context) =>
      _RenderOverhang(right);
}

class _RenderOverhang extends RenderShiftedBox {
  _RenderOverhang(this._right) : super(null);

  final double _right;

  static const _out = 9.0;

  _RenderHost? _host;

  @override
  void attach(PipelineOwner owner) {
    super.attach(owner);
    RenderObject? at = parent;
    while (at != null && at is! _RenderHost) {
      at = at.parent;
    }
    _host = at as _RenderHost?;
    _host?.signs.add(this);
  }

  @override
  void detach() {
    _host?.signs.remove(this);
    super.detach();
  }

  Size _less(Size whole) => Size(whole.width - _right, whole.height - 2 * _out);

  @override
  double computeMinIntrinsicHeight(double width) =>
      super.computeMinIntrinsicHeight(width) - 2 * _out;

  @override
  double computeMaxIntrinsicHeight(double width) =>
      super.computeMaxIntrinsicHeight(width) - 2 * _out;

  @override
  double computeMinIntrinsicWidth(double height) =>
      super.computeMinIntrinsicWidth(height) - _right;

  @override
  double computeMaxIntrinsicWidth(double height) =>
      super.computeMaxIntrinsicWidth(height) - _right;

  @override
  Size computeDryLayout(BoxConstraints constraints) =>
      _less(child!.getDryLayout(constraints.loosen()));

  @override
  void performLayout() {
    child!.layout(constraints.loosen(), parentUsesSize: true);
    size = _less(child!.size);
    (child!.parentData! as BoxParentData).offset = const Offset(0, -_out);
  }

  bool _isHit(BoxHitTestResult result, Offset onHost) =>
      result.addWithPaintTransform(
        transform: child!.getTransformTo(_host),
        position: onHost,
        hitTest: (result, at) => child!.hitTest(result, position: at),
      );
}

/// The box around some [Overhang]s; they are asked first.
class OverhangHost extends SingleChildRenderObjectWidget {
  const OverhangHost({required super.child, super.key});

  @override
  RenderObject createRenderObject(BuildContext context) => _RenderHost();
}

class _RenderHost extends RenderProxyBox {
  final Set<_RenderOverhang> signs = {};

  @override
  bool hitTestChildren(BoxHitTestResult result, {required Offset position}) =>
      signs.any((sign) => sign._isHit(result, position)) ||
      super.hitTestChildren(result, position: position);
}
