import 'package:flutter_test/flutter_test.dart';
import 'package:xarajat_tracker/models/models.dart';
import 'package:xarajat_tracker/providers/providers.dart';

import 'helpers.dart';

void main() {
  test('birinchi kirishdan keyin hisoblar, kategoriyalar va amallar serverdan olinadi', () async {
    final backend = FakeBackend(remote: [mkTx('r1', type: expense, amount: 1000)]);
    final c = await makeContainer(backend: backend);
    addTearDown(c.dispose);
    await c.read(dataProvider.future);
    await c.read(dataProvider.notifier).sync();

    final d = c.read(appDataProvider);
    expect(d.accounts.length, 2);
    expect(d.categories.length, 4);
    expect(d.txs.keys, ['r1']);
    expect(d.lastSync, backend.serverTime);
    expect(c.read(syncStatusProvider).error, isNull);
  });

  test('oflayn qo\'shilgan amal saqlanadi, keyin yuboriladi', () async {
    final backend = FakeBackend()..offline = true;
    final c = await makeContainer(backend: backend, seed: seedData([]));
    addTearDown(c.dispose);
    await c.read(dataProvider.future);
    final n = c.read(dataProvider.notifier);

    final id = await n.addTx(type: expense, amount: 25000, accountId: 'a-karta', categoryId: 'c-food', note: ' tushlik ');
    await n.sync();

    var d = c.read(appDataProvider);
    expect(d.txs[id]!.note, 'tushlik');
    expect(d.dirty, {id}, reason: 'internet yo\'q — yuborilmagan bo\'lib qoladi');
    expect(c.read(syncStatusProvider).error, isNotNull);
    // Lokal kesh yangilangan (ilova yopilsa ham yo'qolmaydi)
    expect(c.read(localStoreProvider).load().dirty, {id});

    backend.offline = false;
    await n.sync();
    d = c.read(appDataProvider);
    expect(backend.pushed.map((t) => t.id), contains(id));
    expect(d.dirty, isEmpty);
    expect(c.read(syncStatusProvider).error, isNull);
  });

  test('o\'chirish serverga deleted_at bilan yuboriladi va balansdan chiqadi', () async {
    final tx = mkTx('t1', type: expense, amount: 5000);
    final backend = FakeBackend();
    final c = await makeContainer(backend: backend, seed: seedData([tx]));
    addTearDown(c.dispose);
    await c.read(dataProvider.future);
    await c.read(dataProvider.notifier).deleteTx('t1');
    await Future<void>.delayed(Duration.zero);
    await c.read(dataProvider.notifier).sync();

    expect(c.read(appDataProvider).activeTxs, isEmpty);
    expect(backend.pushed.any((t) => t.id == 't1' && t.deletedAt != null), isTrue);

    await c.read(dataProvider.notifier).restoreTx('t1');
    expect(c.read(appDataProvider).activeTxs.length, 1);
    await c.read(dataProvider.notifier).sync();
  });

  test('konflikt: serverdagi yangiroq nusxa lokal eskisini almashtiradi', () async {
    final local = mkTx('t1', type: expense, amount: 7000, updated: DateTime.now().subtract(const Duration(hours: 2)));
    final remote = mkTx('t1', type: expense, amount: 1000, updated: DateTime.now());
    final backend = FakeBackend(remote: [remote]);
    final c = await makeContainer(backend: backend, seed: seedData([local], dirty: {'t1'}));
    addTearDown(c.dispose);
    await c.read(dataProvider.future);
    await c.read(dataProvider.notifier).sync();

    expect(backend.pushed, isEmpty, reason: 'server eskisini qabul qilmaydi');
    expect(c.read(appDataProvider).txs['t1']!.amount, 1000);
    expect(c.read(appDataProvider).dirty, isEmpty);
  });

  test('konflikt: lokal yangiroq bo\'lsa serverga yuboriladi', () async {
    final local = mkTx('t1', type: expense, amount: 7000, updated: DateTime.now());
    final remote = mkTx('t1', type: expense, amount: 1000, updated: DateTime.now().subtract(const Duration(hours: 2)));
    final backend = FakeBackend(remote: [remote]);
    final c = await makeContainer(backend: backend, seed: seedData([local], dirty: {'t1'}));
    addTearDown(c.dispose);
    await c.read(dataProvider.future);
    await c.read(dataProvider.notifier).sync();
    expect(backend.pushed.single.amount, 7000);
  });

  test('sync davomida qo\'shilgan amal ham yuboriladi (chaqiriq yo\'qolmaydi)', () async {
    final backend = FakeBackend();
    final c = await makeContainer(backend: backend, seed: seedData([]));
    addTearDown(c.dispose);
    await c.read(dataProvider.future);
    final n = c.read(dataProvider.notifier);
    final first = n.sync(); // jarayon ketayapti...
    final id = await n.addTx(type: expense, amount: 1, accountId: 'a-naqd', categoryId: 'c-food');
    await first;
    await n.sync();
    expect(backend.pushed.map((t) => t.id), contains(id));
    expect(c.read(appDataProvider).dirty, isEmpty);
  });

  test('serverdagi yangi o\'zgarish lokal toza nusxani almashtiradi', () async {
    final old = mkTx('t1', type: expense, amount: 1000, updated: DateTime.now().subtract(const Duration(days: 1)));
    final fresh = mkTx('t1', type: expense, amount: 2000, updated: DateTime.now());
    final c = await makeContainer(backend: FakeBackend(remote: [fresh]), seed: seedData([old]));
    addTearDown(c.dispose);
    await c.read(dataProvider.future);
    await c.read(dataProvider.notifier).sync();
    expect(c.read(appDataProvider).txs['t1']!.amount, 2000);
  });

  test('keyingi sync oxirgi server_time dan boshlanadi', () async {
    final backend = FakeBackend();
    final c = await makeContainer(backend: backend, seed: seedData([]));
    addTearDown(c.dispose);
    await c.read(dataProvider.future);
    await c.read(dataProvider.notifier).sync();
    await c.read(dataProvider.notifier).sync();
    expect(backend.sinceLog.first, '2026-12-01T00:00:00+00:00', reason: 'kesh holatidan boshlanadi');
    expect(backend.sinceLog.last, backend.serverTime, reason: 'keyingisi serverning oxirgi vaqtidan');
  });

  test('tizimga kirmagan foydalanuvchida sync ishlamaydi, chiqishda kesh tozalanadi', () async {
    final backend = FakeBackend();
    final c = await makeContainer(backend: backend, seed: seedData([mkTx('t1', type: expense, amount: 1)]));
    addTearDown(c.dispose);
    expect(await c.read(authProvider.future), isTrue);
    await c.read(dataProvider.future);
    await c.read(authProvider.notifier).logout();
    expect(c.read(authProvider).value, isFalse);
    expect(c.read(localStoreProvider).load().txs, isEmpty);
    expect(await c.read(dataProvider.future), AppData.empty);
  });

  test('link kodi backendga uzatiladi', () async {
    final backend = FakeBackend();
    final c = await makeContainer(backend: backend, loggedIn: false);
    addTearDown(c.dispose);
    expect(await c.read(authProvider.future), isFalse);
    await c.read(authProvider.notifier).link(' 123456 ');
    expect(backend.linkedCode, '123456');
    expect(c.read(authProvider).value, isTrue);
  });
}
