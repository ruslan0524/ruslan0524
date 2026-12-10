import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/calc.dart';
import '../../core/format.dart';
import '../../core/theme.dart';
import '../../models/models.dart';
import '../../providers/providers.dart';
import '../../widgets/animated_money.dart';
import '../../widgets/sparkline.dart';
import '../../widgets/tx_tile.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key, required this.onSeeAll});
  final VoidCallback onSeeAll;

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  bool _hidden = false;

  @override
  Widget build(BuildContext context) {
    final d = ref.watch(appDataProvider);
    final status = ref.watch(syncStatusProvider);
    final now = DateTime.now();
    final txs = d.activeTxs.toList();
    final recent = filterTxs(d).take(8).toList();
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;

    return Scaffold(
      appBar: AppBar(
        toolbarHeight: 68,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Xarajat'),
            Text(fmtLongDate(now), style: tt.bodySmall?.copyWith(color: cs.onSurfaceVariant)),
          ],
        ),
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
          padding: const EdgeInsets.fromLTRB(16, 4, 16, 96),
          children: [
            if (status.error != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Card(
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
              ),
            _HeroCard(
              data: d,
              now: now,
              hidden: _hidden,
              onToggle: () => setState(() => _hidden = !_hidden),
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                for (var i = 0; i < d.accounts.length; i++) ...[
                  if (i > 0) const SizedBox(width: 12),
                  Expanded(child: _AccountTile(account: d.accounts[i], txs: txs, hidden: _hidden)),
                ],
              ],
            ),
            const SizedBox(height: 12),
            _TodayCard(data: d, now: now),
            if (recent.isEmpty)
              _EmptyState(onAdd: () => context.push('/tx/new'))
            else ...[
              _TopCategories(data: d, now: now),
              const SizedBox(height: 20),
              Row(
                children: [
                  Text('Oxirgi amallar', style: tt.titleMedium),
                  const Spacer(),
                  TextButton(onPressed: widget.onSeeAll, child: const Text('Hammasi')),
                ],
              ),
              for (final g in groupByDay(recent))
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Card(
                    clipBehavior: Clip.antiAlias,
                    child: Column(
                      children: [
                        Padding(
                          padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                          child: Row(
                            children: [
                              Text(fmtDay(g.day, now),
                                  style: tt.labelLarge?.copyWith(color: cs.onSurfaceVariant)),
                              const Spacer(),
                              Text(
                                fmtMoney(g.net, signed: true),
                                style: tt.labelLarge?.copyWith(
                                    color: cs.onSurfaceVariant, fontFeatures: tabular),
                              ),
                            ],
                          ),
                        ),
                        for (final t in g.txs)
                          TxTile(
                            tx: t,
                            category: d.category(t.categoryId),
                            account: d.account(t.accountId),
                            onTap: () => context.push('/tx/${t.id}'),
                          ),
                      ],
                    ),
                  ),
                ),
            ],
          ],
        ),
      ),
    );
  }
}

class _HeroCard extends StatelessWidget {
  const _HeroCard({required this.data, required this.now, required this.hidden, required this.onToggle});
  final AppData data;
  final DateTime now;
  final bool hidden;
  final VoidCallback onToggle;

  @override
  Widget build(BuildContext context) {
    final cur = data.accounts.isNotEmpty ? data.accounts.first.currency : 'UZS';
    final month = monthStats(data, now);
    final week = lastDaysExpense(data, now);
    const onHero = Colors.white;
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(28),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: heroGradient,
        ),
        boxShadow: [
          BoxShadow(
            color: brandEmerald.withValues(alpha: 0.30),
            blurRadius: 32,
            offset: const Offset(0, 14),
          ),
        ],
      ),
      clipBehavior: Clip.antiAlias,
      child: Stack(
        children: [
          Positioned(
            right: -40,
            top: -50,
            child: _Circle(size: 170, alpha: 0.10),
          ),
          Positioned(
            right: 50,
            top: 70,
            child: _Circle(size: 80, alpha: 0.07),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(22, 20, 22, 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text('Umumiy balans',
                        style: TextStyle(color: onHero.withValues(alpha: 0.85), fontWeight: FontWeight.w500)),
                    const Spacer(),
                    InkResponse(
                      key: const Key('toggleHidden'),
                      onTap: onToggle,
                      radius: 20,
                      child: Icon(hidden ? Icons.visibility_off : Icons.visibility,
                          color: onHero.withValues(alpha: 0.85), size: 20),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                AnimatedMoney(
                  textKey: const Key('totalBalance'),
                  value: totalBalance(data),
                  currency: cur,
                  hidden: hidden,
                  style: const TextStyle(color: onHero, fontSize: 36, fontWeight: FontWeight.w800, height: 1.1),
                  currencyStyle: TextStyle(
                      color: onHero.withValues(alpha: 0.8), fontSize: 16, fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: _Pill(
                        icon: Icons.arrow_downward,
                        label: 'Kirim',
                        value: hidden ? '••••' : fmtMoney(month.income, currency: cur),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _Pill(
                        icon: Icons.arrow_upward,
                        label: 'Chiqim',
                        value: hidden ? '••••' : fmtMoney(month.expense, currency: cur),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text('Oxirgi 7 kun xarajati',
                    style: TextStyle(color: onHero.withValues(alpha: 0.75), fontSize: 12)),
                Sparkline(values: week, color: onHero, height: 48),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Circle extends StatelessWidget {
  const _Circle({required this.size, required this.alpha});
  final double size;
  final double alpha;
  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(shape: BoxShape.circle, color: Colors.white.withValues(alpha: alpha)),
      );
}

class _Pill extends StatelessWidget {
  const _Pill({required this.icon, required this.label, required this.value});
  final IconData icon;
  final String label;
  final String value;
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.16),
          borderRadius: BorderRadius.circular(16),
        ),
        child: Row(
          children: [
            Icon(icon, size: 16, color: Colors.white),
            const SizedBox(width: 8),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(label, style: TextStyle(color: Colors.white.withValues(alpha: 0.75), fontSize: 11)),
                  Text(
                    value,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                        color: Colors.white, fontWeight: FontWeight.w700, fontSize: 13, fontFeatures: tabular),
                  ),
                ],
              ),
            ),
          ],
        ),
      );
}

class _AccountTile extends StatelessWidget {
  const _AccountTile({required this.account, required this.txs, required this.hidden});
  final Account account;
  final List<Tx> txs;
  final bool hidden;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final isCard = account.type == 'karta';
    final bal = accountBalance(account, txs);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(7),
                  decoration: BoxDecoration(
                    color: (isCard ? const Color(0xFF38BDF8) : const Color(0xFFFB923C)).withValues(alpha: 0.16),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Icon(isCard ? Icons.credit_card : Icons.payments_outlined,
                      size: 18, color: isCard ? const Color(0xFF38BDF8) : const Color(0xFFFB923C)),
                ),
                const SizedBox(width: 8),
                Text(account.name, style: TextStyle(color: cs.onSurfaceVariant)),
              ],
            ),
            const SizedBox(height: 10),
            Text(
              hidden ? '••••••' : fmtMoney(bal, currency: account.currency),
              key: Key('balance_${account.type}'),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                  fontWeight: FontWeight.w700,
                  fontSize: 15,
                  fontFeatures: tabular,
                  color: bal < 0 ? expenseColor : cs.onSurface),
            ),
          ],
        ),
      ),
    );
  }
}

class _TodayCard extends StatelessWidget {
  const _TodayCard({required this.data, required this.now});
  final AppData data;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final month = monthStats(data, now);
    final avg = month.expense / now.day;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: expenseColor.withValues(alpha: 0.14),
                borderRadius: BorderRadius.circular(14),
              ),
              child: const Icon(Icons.trending_down, color: expenseColor),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Bugungi xarajat', style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 2),
                  Text('O\'rtacha kuniga ${fmtMoney(avg)}',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(color: cs.onSurfaceVariant)),
                ],
              ),
            ),
            Text(
              fmtMoney(todayExpense(data, now)),
              key: const Key('todayExpense'),
              style: Theme.of(context)
                  .textTheme
                  .titleMedium
                  ?.copyWith(fontWeight: FontWeight.w800, fontFeatures: tabular),
            ),
          ],
        ),
      ),
    );
  }
}

class _TopCategories extends StatelessWidget {
  const _TopCategories({required this.data, required this.now});
  final AppData data;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final top = monthStats(data, now).byCategory.take(3).toList();
    if (top.isEmpty) return const SizedBox.shrink();
    final cs = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Bu oy eng ko\'p xarajat', style: Theme.of(context).textTheme.titleSmall),
              const SizedBox(height: 12),
              for (final s in top)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Row(
                    children: [
                      CategoryBadge(category: s.category, size: 36),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Expanded(child: Text(s.category?.name ?? 'Boshqa')),
                                Text(fmtMoney(s.amount),
                                    style: const TextStyle(fontWeight: FontWeight.w600, fontFeatures: tabular)),
                              ],
                            ),
                            const SizedBox(height: 6),
                            ClipRRect(
                              borderRadius: BorderRadius.circular(4),
                              child: TweenAnimationBuilder<double>(
                                tween: Tween(begin: 0, end: s.share),
                                duration: const Duration(milliseconds: 700),
                                curve: Curves.easeOutCubic,
                                builder: (_, v, _) => LinearProgressIndicator(
                                  value: v,
                                  minHeight: 6,
                                  color: categoryColor(s.category?.slug),
                                  backgroundColor: cs.surfaceContainerHighest,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({required this.onAdd});
  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    return Padding(
      padding: const EdgeInsets.fromLTRB(8, 36, 8, 0),
      child: Column(
        children: [
          Container(
            width: 96,
            height: 96,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: const LinearGradient(
                  begin: Alignment.topLeft, end: Alignment.bottomRight, colors: heroGradient),
              boxShadow: [BoxShadow(color: brandEmerald.withValues(alpha: 0.3), blurRadius: 24)],
            ),
            child: const Icon(Icons.account_balance_wallet_rounded, color: Colors.white, size: 44),
          ),
          const SizedBox(height: 20),
          Text('Hali amal yo\'q', style: tt.titleLarge),
          const SizedBox(height: 6),
          Text('Birinchi xarajat yoki daromadingizni qo\'shing',
              textAlign: TextAlign.center, style: tt.bodyMedium?.copyWith(color: cs.onSurfaceVariant)),
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              color: cs.surfaceContainerHigh,
              borderRadius: BorderRadius.circular(14),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.telegram, size: 18),
                const SizedBox(width: 8),
                Text('Botga yozing: 25000 tushlik karta', style: tt.bodySmall),
              ],
            ),
          ),
          const SizedBox(height: 20),
          FilledButton.icon(
            onPressed: onAdd,
            icon: const Icon(Icons.add),
            label: const Text('Birinchi amalni qo\'shish'),
          ),
        ],
      ),
    );
  }
}
