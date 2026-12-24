import 'package:flutter/material.dart';

class CopyText extends StatefulWidget {
  const CopyText(this.text, {required this.style, super.key});

  final String text;
  final TextStyle style;

  @override
  State<CopyText> createState() => _CopyTextState();
}

class _CopyTextState extends State<CopyText> {
  final _focus = FocusNode(skipTraversal: true);

  @override
  void dispose() {
    _focus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => SelectionArea(
    focusNode: _focus,
    contextMenuBuilder: (context, area) =>
        AdaptiveTextSelectionToolbar.buttonItems(
          anchors: area.contextMenuAnchors,
          buttonItems: [
            for (final item in area.contextMenuButtonItems)
              if (item.type == ContextMenuButtonType.copy ||
                  item.type == ContextMenuButtonType.selectAll)
                item,
          ],
        ),
    child: Text(widget.text, style: widget.style),
  );
}
