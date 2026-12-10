import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/calc.dart';
import '../../core/format.dart';
import '../../models/models.dart';
import '../../providers/providers.dart';
import '../../widgets/tx_tile.dart';

class HistoryScreen extends ConsumerStatefulWidget {
  const HistoryScreen({super.key});

  @override
  ConsumerState<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends ConsumerState<HistoryScreen> {
  String? _categoryId;
  String? _accountId;
  String? _type;

  @override
  Widget build(BuildContext context) {
    final d = ref.watch(appDataProvider);
    final list = filterTxs(d, categoryId: _categoryId, accountId: _accountId, type: _type);
    final now = DateTime.now();

    // Sana sarlavhalari bilan tekis ro'yxat.
    final items = <Object>[];
    DateTime? lastDay;
    for (final t in list) {
      final day = startOfDay(t.occurredAt.toLocal());
      if (lastDay != day) {
        items.add(day);
        lastDay = day;
      }
      items.add(t);
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Tarix')),
      body: Column(
        children: [
          _Filters(
            data: d,
            type: _type,
            categoryId: _categoryId,
            accountId: _accountId,
            onType: (v) => setState(() => _type = v),
            onCategory: (v) => setState(() => _categoryId = v),
            onAccount: (v) => setState(() => _accountId = v),
          ),
          const Divider(height: 1),
          Expanded(
            child: list.isEmpty
                ? const Center(child: Text('Amallar topilmadi'))
                : ListView.builder(
                    padding: const EdgeInsets.only(bottom: 96),
                    itemCount: items.length,
                    itemBuilder: (context, i) {
                      final item = items[i];
                      if (item is DateTime) {
                        return Padding(
                          padding: const EdgeInsets.fromLTRB(16, 16, 16, 4),
                          child: Text(
                            fmtDay(item, now),
                            style: Theme.of(context).textTheme.labelLarge,
                          ),
                        );
                      }
                      final t = item as Tx;
                      return Dismissible(
                        key: ValueKey(t.id),
                        direction: DismissDirection.endToStart,
                        background: Container(
                          color: Theme.of(context).colorScheme.error,
                          alignment: Alignment.centerRight,
                          padding: const EdgeInsets.only(right: 24),
                          child: const Icon(Icons.delete, color: Colors.white),
                        ),
                        onDismissed: (_) {
                          ref.read(dataProvider.notifier).deleteTx(t.id);
                          ScaffoldMessenger.of(context)
                            ..clearSnackBars()
                            ..showSnackBar(SnackBar(
                              content: const Text('Amal o\'chirildi'),
                              action: SnackBarAction(
                                label: 'Qaytarish',
                                onPressed: () => ref.read(dataProvider.notifier).restoreTx(t.id),
                              ),
                            ));
                        },
                        child: TxTile(
                          tx: t,
                          category: d.category(t.categoryId),
                          account: d.account(t.accountId),
                          onTap: () => context.push('/tx/${t.id}'),
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}

class _Filters extends StatelessWidget {
  const _Filters({
    required this.data,
    required this.type,
    required this.categoryId,
    required this.accountId,
    required this.onType,
    required this.onCategory,
    required this.onAccount,
  });

  final AppData data;
  final String? type;
  final String? categoryId;
  final String? accountId;
  final ValueChanged<String?> onType;
  final ValueChanged<String?> onCategory;
  final ValueChanged<String?> onAccount;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 8,
            children: [
              for (final (value, label) in [(null, 'Hammasi'), (expense, 'Chiqim'), (income, 'Kirim')])
                ChoiceChip(
                  key: Key('type_${value ?? 'all'}'),
                  label: Text(label),
                  selected: type == value,
                  onSelected: (_) => onType(value),
                ),
            ],
          ),
          Row(
            children: [
              Expanded(
                child: DropdownButton<String?>(
                  key: const Key('filterCategory'),
                  isExpanded: true,
                  value: categoryId,
                  hint: const Text('Kategoriya'),
                  items: [
                    const DropdownMenuItem<String?>(value: null, child: Text('Barcha kategoriyalar')),
                    for (final c in data.categories)
                      DropdownMenuItem<String?>(value: c.id, child: Text('${c.icon ?? ''} ${c.name}')),
                  ],
                  onChanged: onCategory,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: DropdownButton<String?>(
                  key: const Key('filterAccount'),
                  isExpanded: true,
                  value: accountId,
                  hint: const Text('Hisob'),
                  items: [
                    const DropdownMenuItem<String?>(value: null, child: Text('Barcha hisoblar')),
                    for (final a in data.accounts) DropdownMenuItem<String?>(value: a.id, child: Text(a.name)),
                  ],
                  onChanged: onAccount,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
