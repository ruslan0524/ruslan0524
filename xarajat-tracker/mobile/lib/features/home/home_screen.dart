import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/calc.dart';
import '../../core/format.dart';
import '../../models/models.dart';
import '../../providers/providers.dart';
import '../../widgets/tx_tile.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key, required this.onSeeAll});
  final VoidCallback onSeeAll;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final d = ref.watch(appDataProvider);
    final status = ref.watch(syncStatusProvider);
    final txs = d.activeTxs.toList();
    final recent = filterTxs(d).take(5).toList();
    final cs = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Xarajat tracker'),
        actions: [
          if (status.syncing)
            const Padding(
              padding: EdgeInsets.all(16),
              child: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)),
            )
          else
            IconButton(
              tooltip: status.error ?? 'Sinxronlash',
              icon: Icon(status.error != null ? Icons.cloud_off : Icons.sync),
              onPressed: () => ref.read(dataProvider.notifier).sync(),
            ),
          PopupMenuButton<String>(
            onSelected: (v) async {
              if (v == 'logout') await ref.read(authProvider.notifier).logout();
            },
            itemBuilder: (_) => const [PopupMenuItem(value: 'logout', child: Text('Chiqish'))],
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => ref.read(dataProvider.notifier).sync(),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
          children: [
            if (status.error != null)
              Card(
                color: cs.errorContainer,
                child: ListTile(
                  dense: true,
                  leading: Icon(Icons.cloud_off, color: cs.onErrorContainer),
                  title: Text(
                    '${status.error}\nO\'zgarishlar telefonda saqlanadi.',
                    style: TextStyle(color: cs.onErrorContainer),
                  ),
                ),
              ),
            _BalanceCard(data: d, txs: txs),
            const SizedBox(height: 12),
            Card(
              child: ListTile(
                leading: const Icon(Icons.trending_down, color: expenseColor),
                title: const Text('Bugungi xarajat'),
                trailing: Text(
                  fmtMoney(todayExpense(d, DateTime.now())),
                  key: const Key('todayExpense'),
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Text('Oxirgi amallar', style: Theme.of(context).textTheme.titleMedium),
                const Spacer(),
                TextButton(onPressed: onSeeAll, child: const Text('Hammasi')),
              ],
            ),
            if (recent.isEmpty)
              const Padding(
                padding: EdgeInsets.all(32),
                child: Center(child: Text('Hali amal yo\'q.\n«+ Qo\'shish» tugmasini bosing.', textAlign: TextAlign.center)),
              ),
            for (final t in recent)
              TxTile(
                tx: t,
                category: d.category(t.categoryId),
                account: d.account(t.accountId),
                onTap: () => context.push('/tx/${t.id}'),
              ),
          ],
        ),
      ),
    );
  }
}

class _BalanceCard extends StatelessWidget {
  const _BalanceCard({required this.data, required this.txs});
  final AppData data;
  final List<Tx> txs;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final cur = data.accounts.isNotEmpty ? data.accounts.first.currency : 'UZS';
    return Card(
      color: cs.primaryContainer,
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Joriy balans', style: TextStyle(color: cs.onPrimaryContainer)),
            const SizedBox(height: 4),
            Text(
              fmtMoney(totalBalance(data), currency: cur),
              key: const Key('totalBalance'),
              style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    color: cs.onPrimaryContainer,
                    fontWeight: FontWeight.bold,
                  ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                for (final a in data.accounts)
                  Expanded(
                    child: Row(
                      children: [
                        Icon(a.type == 'karta' ? Icons.credit_card : Icons.payments_outlined,
                            color: cs.onPrimaryContainer),
                        const SizedBox(width: 8),
                        Flexible(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(a.name, style: TextStyle(color: cs.onPrimaryContainer)),
                              Text(
                                fmtMoney(accountBalance(a, txs), currency: a.currency),
                                key: Key('balance_${a.type}'),
                                style: TextStyle(color: cs.onPrimaryContainer, fontWeight: FontWeight.w600),
                                overflow: TextOverflow.ellipsis,
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
