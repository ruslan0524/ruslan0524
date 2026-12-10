import 'package:material_ui/material_ui.dart';

import '../core/format.dart';
import '../models/models.dart';

const incomeColor = Color(0xFF2E7D32);
const expenseColor = Color(0xFFC62828);

/// Kategoriya slug'iga mos doimiy rang (diagramma va ikonkalar uchun).
Color categoryColor(String? slug) => switch (slug) {
      'oziq-ovqat' => const Color(0xFFEF6C00),
      'transport' => const Color(0xFF1E88E5),
      'oqish' => const Color(0xFF8E24AA),
      'uy-rozgor' => const Color(0xFF6D4C41),
      'shaxsiy' => const Color(0xFFD81B60),
      'daromad' => incomeColor,
      _ => const Color(0xFF78909C),
    };

class TxTile extends StatelessWidget {
  const TxTile({super.key, required this.tx, required this.category, required this.account, this.onTap});

  final Tx tx;
  final Category? category;
  final Account? account;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final color = tx.isExpense ? expenseColor : incomeColor;
    final title = (tx.note?.isNotEmpty ?? false) ? tx.note! : (category?.name ?? 'Boshqa');
    return ListTile(
      onTap: onTap,
      leading: CircleAvatar(
        backgroundColor: categoryColor(category?.slug).withValues(alpha: 0.15),
        child: Text(category?.icon ?? '📦', style: const TextStyle(fontSize: 20)),
      ),
      title: Text(title, maxLines: 1, overflow: TextOverflow.ellipsis),
      subtitle: Text('${category?.name ?? '—'} • ${account?.name ?? '—'} • ${fmtTime(tx.occurredAt.toLocal())}'),
      trailing: Text(
        fmtMoney(tx.isExpense ? -tx.amount : tx.amount, currency: tx.currency, signed: true),
        style: TextStyle(color: color, fontWeight: FontWeight.w600),
      ),
    );
  }
}
