import 'package:material_ui/material_ui.dart';

import '../core/format.dart';
import '../core/theme.dart';
import '../models/models.dart';

const incomeColor = Color(0xFF10B981);
const expenseColor = Color(0xFFF43F5E);

/// Kategoriya slug'iga mos doimiy rang (diagramma va ikonkalar uchun).
Color categoryColor(String? slug) => switch (slug) {
      'oziq-ovqat' => const Color(0xFFFB923C),
      'transport' => const Color(0xFF38BDF8),
      'oqish' => const Color(0xFFA78BFA),
      'uy-rozgor' => const Color(0xFFD6A15C),
      'shaxsiy' => const Color(0xFFF472B6),
      'daromad' => incomeColor,
      _ => const Color(0xFF94A3B8),
    };

/// Kategoriya belgisi: rangli yumaloq kvadrat ichida emoji.
class CategoryBadge extends StatelessWidget {
  const CategoryBadge({super.key, required this.category, this.size = 44});
  final Category? category;
  final double size;

  @override
  Widget build(BuildContext context) {
    final color = categoryColor(category?.slug);
    return Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.16),
        borderRadius: BorderRadius.circular(size * 0.34),
      ),
      child: Text(category?.icon ?? '📦', style: TextStyle(fontSize: size * 0.46)),
    );
  }
}

class TxTile extends StatelessWidget {
  const TxTile({super.key, required this.tx, required this.category, required this.account, this.onTap});

  final Tx tx;
  final Category? category;
  final Account? account;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final title = (tx.note?.isNotEmpty ?? false) ? tx.note! : (category?.name ?? 'Boshqa');
    final amountColor = tx.isExpense ? cs.onSurface : incomeColor;
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        child: Row(
          children: [
            CategoryBadge(category: category),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, maxLines: 1, overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.titleSmall),
                  const SizedBox(height: 2),
                  Text(
                    '${category?.name ?? '—'} • ${account?.name ?? '—'} • ${fmtTime(tx.occurredAt.toLocal())}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(color: cs.onSurfaceVariant),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 12),
            Text(
              fmtMoney(tx.isExpense ? -tx.amount : tx.amount, currency: tx.currency, signed: true),
              style: TextStyle(color: amountColor, fontWeight: FontWeight.w700, fontFeatures: tabular),
            ),
          ],
        ),
      ),
    );
  }
}
