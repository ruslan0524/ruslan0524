import 'package:fl_chart/fl_chart.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/calc.dart';
import '../../core/format.dart';
import '../../providers/providers.dart';
import '../../widgets/tx_tile.dart';

class StatsScreen extends ConsumerStatefulWidget {
  const StatsScreen({super.key});

  @override
  ConsumerState<StatsScreen> createState() => _StatsScreenState();
}

class _StatsScreenState extends ConsumerState<StatsScreen> {
  late DateTime _month = startOfMonth(DateTime.now());

  @override
  Widget build(BuildContext context) {
    final d = ref.watch(appDataProvider);
    final stats = monthStats(d, _month);
    final totals = monthlyTotals(d, _month);
    final cur = d.accounts.isNotEmpty ? d.accounts.first.currency : 'UZS';
    final isCurrentMonth = _month == startOfMonth(DateTime.now());
    final maxY = totals.fold<double>(0, (m, t) => [m, t.income, t.expense].reduce((a, b) => a > b ? a : b));

    return Scaffold(
      appBar: AppBar(title: const Text('Statistika')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              IconButton(
                key: const Key('prevMonth'),
                icon: const Icon(Icons.chevron_left),
                onPressed: () => setState(() => _month = prevMonth(_month)),
              ),
              Text(monthName(_month), key: const Key('monthTitle'), style: Theme.of(context).textTheme.titleMedium),
              IconButton(
                key: const Key('nextMonth'),
                icon: const Icon(Icons.chevron_right),
                onPressed: isCurrentMonth ? null : () => setState(() => _month = nextMonth(_month)),
              ),
            ],
          ),
          Row(
            children: [
              Expanded(child: _Stat(label: 'Kirim', value: stats.income, color: incomeColor, cur: cur, k: 'statIncome')),
              const SizedBox(width: 8),
              Expanded(child: _Stat(label: 'Chiqim', value: stats.expense, color: expenseColor, cur: cur, k: 'statExpense')),
              const SizedBox(width: 8),
              Expanded(
                child: _Stat(
                  label: 'Farq',
                  value: stats.net,
                  color: stats.net >= 0 ? incomeColor : expenseColor,
                  cur: cur,
                  k: 'statNet',
                ),
              ),
            ],
          ),
          const SizedBox(height: 24),
          Text('Chiqim kategoriyalari', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 12),
          if (stats.byCategory.isEmpty)
            const Padding(padding: EdgeInsets.all(24), child: Center(child: Text('Bu oyda chiqim yo\'q')))
          else ...[
            SizedBox(
              height: 200,
              child: PieChart(PieChartData(
                sectionsSpace: 2,
                centerSpaceRadius: 48,
                sections: [
                  for (final s in stats.byCategory)
                    PieChartSectionData(
                      value: s.amount,
                      color: categoryColor(s.category?.slug),
                      radius: 44,
                      title: s.share >= 0.08 ? '${(s.share * 100).round()}%' : '',
                      titleStyle: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 12),
                    ),
                ],
              )),
            ),
            const SizedBox(height: 8),
            for (final s in stats.byCategory)
              ListTile(
                dense: true,
                leading: CircleAvatar(radius: 8, backgroundColor: categoryColor(s.category?.slug)),
                title: Text('${s.category?.icon ?? ''} ${s.category?.name ?? 'Boshqa'}'),
                subtitle: Text('${(s.share * 100).toStringAsFixed(0)}%'),
                trailing: Text(fmtMoney(s.amount, currency: cur)),
              ),
          ],
          const SizedBox(height: 24),
          Text('Oxirgi 6 oy', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 12),
          SizedBox(
            height: 200,
            child: BarChart(BarChartData(
              maxY: maxY == 0 ? 1 : maxY * 1.15,
              gridData: const FlGridData(show: false),
              borderData: FlBorderData(show: false),
              barTouchData: BarTouchData(enabled: false),
              titlesData: FlTitlesData(
                leftTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                rightTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                bottomTitles: AxisTitles(
                  sideTitles: SideTitles(
                    showTitles: true,
                    getTitlesWidget: (v, meta) => Padding(
                      padding: const EdgeInsets.only(top: 6),
                      child: Text(shortMonth(totals[v.toInt()].month), style: const TextStyle(fontSize: 11)),
                    ),
                  ),
                ),
              ),
              barGroups: [
                for (var i = 0; i < totals.length; i++)
                  BarChartGroupData(x: i, barsSpace: 4, barRods: [
                    BarChartRodData(toY: totals[i].income, color: incomeColor, width: 10),
                    BarChartRodData(toY: totals[i].expense, color: expenseColor, width: 10),
                  ]),
              ],
            )),
          ),
          const SizedBox(height: 8),
          const Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              CircleAvatar(radius: 5, backgroundColor: incomeColor),
              SizedBox(width: 4),
              Text('Kirim'),
              SizedBox(width: 16),
              CircleAvatar(radius: 5, backgroundColor: expenseColor),
              SizedBox(width: 4),
              Text('Chiqim'),
            ],
          ),
        ],
      ),
    );
  }
}

class _Stat extends StatelessWidget {
  const _Stat({required this.label, required this.value, required this.color, required this.cur, required this.k});
  final String label;
  final double value;
  final Color color;
  final String cur;
  final String k;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: Theme.of(context).textTheme.labelMedium),
              const SizedBox(height: 4),
              FittedBox(
                fit: BoxFit.scaleDown,
                child: Text(
                  fmtMoney(value, currency: cur),
                  key: Key(k),
                  style: TextStyle(color: color, fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
        ),
      );
}
