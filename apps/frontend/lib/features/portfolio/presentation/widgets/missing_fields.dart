import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_check.dart';

/// What is still needed or wrong, above the form; a tap goes to the field.
class MissingFields extends StatelessWidget {
  const MissingFields(this.check, {required this.onJump, super.key});

  final PaymentCheck check;
  final ValueChanged<PayField> onJump;

  @override
  Widget build(BuildContext context) {
    final open = check.open;
    if (open.isEmpty) return const SizedBox.shrink();
    final empty = open.where(check.isEmpty).length;
    final wrong = open.length - empty;
    return RedBox(
      title: empty == 0
          ? check.words.portfolioCheckMarked
          : wrong == 0
          ? check.words.detailsNeeded(empty)
          : check.words.portfolioNeededAndWrong(empty, wrong),
      children: [
        Wrap(
          spacing: 14,
          children: [
            for (final field in open)
              TextButton(
                style: TextButton.styleFrom(
                  foregroundColor: AppColor.error,
                  minimumSize: const Size.square(AppSize.touch),
                  padding: EdgeInsets.zero,
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  textStyle: PortfolioText.chip.copyWith(
                    decoration: TextDecoration.underline,
                  ),
                ),
                onPressed: () => onJump(field),
                child: Text(check.nameOf(field)),
              ),
          ],
        ),
      ],
    );
  }
}
