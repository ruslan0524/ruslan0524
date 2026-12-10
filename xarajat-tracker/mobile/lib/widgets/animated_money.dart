import 'package:material_ui/material_ui.dart';

import '../core/format.dart';
import '../core/theme.dart';

/// Summa o'zgarganda raqam silliq sanalib o'sadi/kamayadi.
/// Matn `Text.rich` bo'lib, oddiy matni `fmtMoney` bilan bir xil ("1 160 000 UZS").
class AnimatedMoney extends StatelessWidget {
  const AnimatedMoney({
    super.key,
    required this.value,
    required this.currency,
    required this.style,
    this.currencyStyle,
    this.textKey,
    this.hidden = false,
    this.duration = const Duration(milliseconds: 800),
  });

  final double value;
  final String currency;
  final TextStyle style;
  final TextStyle? currencyStyle;
  final Key? textKey;
  final bool hidden; // maxfiylik rejimi
  final Duration duration;

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween<double>(begin: 0, end: value),
      duration: duration,
      curve: Curves.easeOutCubic,
      builder: (context, v, _) {
        final shown = (v - value).abs() < 0.005 ? value : v.roundToDouble();
        final sign = shown < 0 ? '−' : '';
        final number = hidden ? '••••••' : '$sign${fmtNum(shown.abs())}';
        return Text.rich(
          key: textKey,
          TextSpan(children: [
            TextSpan(text: number, style: style.copyWith(fontFeatures: tabular)),
            TextSpan(text: ' $currency', style: currencyStyle ?? style.copyWith(fontSize: (style.fontSize ?? 16) * 0.45)),
          ]),
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
        );
      },
    );
  }
}
