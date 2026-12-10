import 'package:flutter_test/flutter_test.dart';
import 'package:xarajat_tracker/core/calc.dart';
import 'package:xarajat_tracker/core/format.dart';
import 'package:xarajat_tracker/models/models.dart';

import 'helpers.dart';

void main() {
  final now = DateTime(2026, 12, 10, 12);

  AppData data() => seedData([
        mkTx('1', type: income, amount: 1200000, account: 'a-karta', category: 'c-inc', at: now),
        mkTx('2', type: expense, amount: 25000, account: 'a-karta', at: now),
        mkTx('3', type: expense, amount: 10000, category: 'c-trans', at: now),
        mkTx('4', type: expense, amount: 5000, at: now.subtract(const Duration(days: 1))),
        mkTx('5', type: expense, amount: 99999, at: now, deleted: now), // o'chirilgan hisobga olinmaydi
        mkTx('6', type: expense, amount: 40000, at: DateTime(2026, 11, 20)),
      ]);

  test('balans hisob bo\'yicha va jami', () {
    final d = data();
    final txs = d.activeTxs.toList();
    expect(accountBalance(accKarta, txs), 1175000);
    expect(accountBalance(accNaqd, txs), -55000); // 10000 + 5000 + 40000
    expect(totalBalance(d), 1120000);
  });

  test('ochilish balansi hisobga olinadi', () {
    const acc = Account(id: 'x', type: 'naqd', name: 'N', currency: 'UZS', openingBalance: 100000);
    expect(accountBalance(acc, [mkTx('1', type: expense, amount: 30000, account: 'x')]), 70000);
  });

  test('bugungi xarajat', () {
    expect(todayExpense(data(), now), 35000);
  });

  test('oylik statistika va kategoriyalar ulushi', () {
    final s = monthStats(data(), DateTime(2026, 12));
    expect(s.income, 1200000);
    expect(s.expense, 40000);
    expect(s.net, 1160000);
    expect(s.byCategory.map((c) => c.category?.slug), ['oziq-ovqat', 'transport']);
    expect(s.byCategory.first.share, closeTo(30000 / 40000, 1e-9));
    expect(s.byCategory.fold<double>(0, (a, c) => a + c.share), closeTo(1, 1e-9));
  });

  test('oy chegarasi: noyabr amali dekabrga kirmaydi', () {
    expect(monthStats(data(), DateTime(2026, 11)).expense, 40000);
  });

  test('so\'nggi 6 oy', () {
    final t = monthlyTotals(data(), DateTime(2026, 12));
    expect(t.length, 6);
    expect(t.last.expense, 40000);
    expect(t[4].expense, 40000); // noyabr
    expect(t.first.month, DateTime(2026, 7));
  });

  test('filter va tartib', () {
    final d = data();
    expect(filterTxs(d).map((t) => t.id).first, anyOf('1', '2', '3')); // bugungi birinchi
    expect(filterTxs(d).any((t) => t.id == '5'), isFalse);
    expect(filterTxs(d, type: income).map((t) => t.id), ['1']);
    expect(filterTxs(d, accountId: 'a-karta').length, 2);
    expect(filterTxs(d, categoryId: 'c-trans').map((t) => t.id), ['3']);
  });

  test('summa formati va parseri', () {
    expect(fmtMoney(25000), '25 000 UZS');
    expect(fmtMoney(-1200000, signed: true), '−1 200 000 UZS');
    expect(fmtMoney(1500, signed: true), '+1 500 UZS');
    expect(parseAmount('25 000'), 25000);
    expect(parseAmount('1,5'), 1.5);
    expect(parseAmount('abc'), isNull);
  });

  test('model JSON aylanishi (serverdagi satr summalar)', () {
    final tx = Tx.fromJson({
      'id': 'x', 'account_id': 'a', 'category_id': 'c', 'type': 'expense', 'amount': '25000.00',
      'currency': 'UZS', 'note': null, 'source': 'bot',
      'occurred_at': '2026-12-10T05:00:00Z', 'created_at': '2026-12-10T05:00:00Z',
      'updated_at': '2026-12-10T05:00:01+00:00', 'deleted_at': null,
    });
    expect(tx.amount, 25000);
    expect(tx.occurredAt.isUtc, isTrue);
    final back = Tx.fromJson(tx.toJson());
    expect(back.amount, 25000);
    expect(back.updatedAt, tx.updatedAt);
    expect(tx.toJson()['amount'], '25000.00');

    final d = AppData.fromJson(seedData([tx], dirty: {'x'}).toJson());
    expect(d.dirty, {'x'});
    expect(d.txs['x']!.amount, 25000);
    expect(d.accounts.length, 2);
  });

  test('oxirgi 7 kun chiqimi (eskidan yangiga)', () {
    final w = lastDaysExpense(data(), now);
    expect(w.length, 7);
    expect(w.last, 35000); // bugun
    expect(w[5], 5000); // kecha
    expect(w.first, 0);
  });

  test('kunlar bo\'yicha guruhlash va kun natijasi', () {
    final sorted = filterTxs(data());
    final g = groupByDay(sorted.take(4).toList());
    expect(g.first.day, DateTime(2026, 12, 10));
    expect(g.first.net, 1200000 - 25000 - 10000);
    expect(g.length, 2);
  });

  test('uzun sana', () {
    expect(fmtLongDate(DateTime(2026, 12, 10)), '10 Dekabr, Payshanba');
  });
}
