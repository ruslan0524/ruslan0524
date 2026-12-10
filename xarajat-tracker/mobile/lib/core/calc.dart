/// Balans va statistika — faqat lokal ma'lumotdan hisoblanadi (oflayn ham ishlaydi).
library;

import '../models/models.dart';

DateTime startOfDay(DateTime d) => DateTime(d.year, d.month, d.day);
DateTime startOfMonth(DateTime d) => DateTime(d.year, d.month);
DateTime nextMonth(DateTime d) => DateTime(d.year, d.month + 1);
DateTime prevMonth(DateTime d) => DateTime(d.year, d.month - 1);

double accountBalance(Account a, Iterable<Tx> activeTxs) {
  var bal = a.openingBalance;
  for (final t in activeTxs) {
    if (t.accountId != a.id) continue;
    bal += t.isExpense ? -t.amount : t.amount;
  }
  return bal;
}

double totalBalance(AppData d) {
  final txs = d.activeTxs.toList();
  return d.accounts.fold(0.0, (sum, a) => sum + accountBalance(a, txs));
}

/// [from] <= vaqt < [to] (lokal vaqt bo'yicha).
Iterable<Tx> inRange(Iterable<Tx> txs, DateTime from, DateTime to) =>
    txs.where((t) {
      final l = t.occurredAt.toLocal();
      return !l.isBefore(from) && l.isBefore(to);
    });

double sumOf(Iterable<Tx> txs, String type) =>
    txs.where((t) => t.type == type).fold(0.0, (s, t) => s + t.amount);

double todayExpense(AppData d, DateTime now) {
  final from = startOfDay(now);
  return sumOf(inRange(d.activeTxs, from, from.add(const Duration(days: 1))), expense);
}

class CategoryShare {
  const CategoryShare(this.category, this.amount, this.share);
  final Category? category;
  final double amount;
  final double share; // 0..1
}

class PeriodStats {
  const PeriodStats({required this.income, required this.expense, required this.byCategory});
  final double income;
  final double expense;
  final List<CategoryShare> byCategory; // chiqim bo'yicha, kamayish tartibida
  double get net => income - expense;
}

PeriodStats monthStats(AppData d, DateTime month) {
  final from = startOfMonth(month);
  final txs = inRange(d.activeTxs, from, nextMonth(from)).toList();
  final exp = sumOf(txs, expense);
  final perCat = <String, double>{};
  for (final t in txs.where((t) => t.isExpense)) {
    perCat[t.categoryId] = (perCat[t.categoryId] ?? 0) + t.amount;
  }
  final shares = [
    for (final e in perCat.entries) CategoryShare(d.category(e.key), e.value, exp == 0 ? 0 : e.value / exp),
  ]..sort((a, b) => b.amount.compareTo(a.amount));
  return PeriodStats(income: sumOf(txs, income), expense: exp, byCategory: shares);
}

/// Oxirgi [count] oy (eskidan yangiga) bo'yicha kirim/chiqim — ustunli diagramma uchun.
List<({DateTime month, double income, double expense})> monthlyTotals(AppData d, DateTime endMonth, {int count = 6}) {
  return [
    for (var i = count - 1; i >= 0; i--)
      () {
        final m = DateTime(endMonth.year, endMonth.month - i);
        final txs = inRange(d.activeTxs, m, nextMonth(m));
        return (month: m, income: sumOf(txs, income), expense: sumOf(txs, expense));
      }(),
  ];
}

/// Tarix ekrani: filtrlangan, yangisi birinchi.
List<Tx> filterTxs(AppData d, {String? categoryId, String? accountId, String? type}) {
  final list = d.activeTxs.where((t) {
    if (categoryId != null && t.categoryId != categoryId) return false;
    if (accountId != null && t.accountId != accountId) return false;
    if (type != null && t.type != type) return false;
    return true;
  }).toList();
  list.sort((a, b) {
    final c = b.occurredAt.compareTo(a.occurredAt);
    return c != 0 ? c : b.createdAt.compareTo(a.createdAt);
  });
  return list;
}

/// Oxirgi [n] kunning (bugun oxirida) kunlik chiqimi, eskidan yangiga.
List<double> lastDaysExpense(AppData d, DateTime now, {int n = 7}) {
  final txs = d.activeTxs.toList();
  return [
    for (var i = n - 1; i >= 0; i--)
      () {
        final from = DateTime(now.year, now.month, now.day - i);
        final to = DateTime(now.year, now.month, now.day - i + 1);
        return sumOf(inRange(txs, from, to), expense);
      }(),
  ];
}

class DayGroup {
  const DayGroup(this.day, this.txs);
  final DateTime day;
  final List<Tx> txs;

  /// Kun natijasi: kirim − chiqim.
  double get net => txs.fold(0.0, (s, t) => s + (t.isExpense ? -t.amount : t.amount));
}

/// Tartiblangan (yangisi birinchi) ro'yxatni kunlar bo'yicha guruhlaydi.
List<DayGroup> groupByDay(List<Tx> sorted) {
  final groups = <DayGroup>[];
  for (final t in sorted) {
    final day = startOfDay(t.occurredAt.toLocal());
    if (groups.isNotEmpty && groups.last.day == day) {
      groups.last.txs.add(t);
    } else {
      groups.add(DayGroup(day, [t]));
    }
  }
  return groups;
}
