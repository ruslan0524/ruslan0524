import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:xarajat_tracker/core/api_client.dart';
import 'package:xarajat_tracker/models/models.dart';
import 'package:xarajat_tracker/providers/providers.dart';

const accNaqd = Account(id: 'a-naqd', type: 'naqd', name: 'Naqd', currency: 'UZS', openingBalance: 0);
const accKarta = Account(id: 'a-karta', type: 'karta', name: 'Karta', currency: 'UZS', openingBalance: 0);

const catFood = Category(id: 'c-food', slug: 'oziq-ovqat', name: 'Oziq-ovqat', kind: 'expense', icon: '🍽');
const catTransport = Category(id: 'c-trans', slug: 'transport', name: 'Transport', kind: 'expense', icon: '🚕');
const catIncome = Category(id: 'c-inc', slug: 'daromad', name: 'Daromad', kind: 'income', icon: '💰');
const catOther = Category(id: 'c-other', slug: 'boshqa', name: 'Boshqa', kind: 'both', icon: '📦');

final allCats = [catFood, catTransport, catIncome, catOther];

Tx mkTx(
  String id, {
  required String type,
  required double amount,
  String account = 'a-naqd',
  String category = 'c-food',
  DateTime? at,
  DateTime? updated,
  DateTime? deleted,
  String? note,
}) {
  final t = (at ?? DateTime.now()).toUtc();
  return Tx(
    id: id,
    accountId: account,
    categoryId: category,
    type: type,
    amount: amount,
    currency: 'UZS',
    note: note,
    occurredAt: t,
    createdAt: t,
    updatedAt: (updated ?? t).toUtc(),
    deletedAt: deleted?.toUtc(),
  );
}

/// Serverning o'rniga: yuborilganlarni yozib boradi, kerak bo'lsa xato beradi.
class FakeBackend implements Backend {
  FakeBackend({this.remote = const [], List<Account>? accounts, List<Category>? categories})
      : accounts = accounts ?? [accNaqd, accKarta],
        categories = categories ?? allCats;

  List<Tx> remote;
  List<Account> accounts;
  List<Category> categories;
  bool offline = false;
  int pulls = 0;
  final pushed = <Tx>[];
  String? lastSince;
  final sinceLog = <String?>[];
  String serverTime = '2026-12-10T10:00:00+00:00';
  String? linkedCode;

  @override
  Future<void> link(String code, {String? deviceName}) async {
    if (offline) throw Exception('offline');
    linkedCode = code;
  }

  @override
  Future<SyncPullResult> pull(String? since) async {
    if (offline) throw Exception('offline');
    pulls++;
    lastSince = since;
    sinceLog.add(since);
    return SyncPullResult(serverTime: serverTime, accounts: accounts, categories: categories, txs: remote);
  }

  @override
  Future<SyncPushResult> push(List<Tx> txs) async {
    if (offline) throw Exception('offline');
    // Haqiqiy server kabi: serverdagi nusxa yangiroq bo'lsa — o'tkazib yuboradi.
    final newerOnServer = {
      for (final t in txs)
        if (remote.any((r) => r.id == t.id && r.updatedAt.isAfter(t.updatedAt))) t.id,
    };
    pushed.addAll(txs.where((t) => !newerOnServer.contains(t.id)));
    return SyncPushResult(applied: {for (final t in txs) if (!newerOnServer.contains(t.id)) t.id}, skipped: newerOnServer);
  }
}

Future<ProviderContainer> makeContainer({
  FakeBackend? backend,
  AppData? seed,
  bool loggedIn = true,
}) async {
  SharedPreferences.setMockInitialValues({});
  final prefs = await SharedPreferences.getInstance();
  final tokens = MemoryTokenStorage();
  if (loggedIn) await tokens.save(access: 'a', refresh: 'r');
  final c = ProviderContainer(overrides: [
    prefsProvider.overrideWithValue(prefs),
    tokenStorageProvider.overrideWithValue(tokens),
    backendProvider.overrideWithValue(backend ?? FakeBackend()),
  ]);
  if (seed != null) await c.read(localStoreProvider).save(seed);
  return c;
}

/// Lokal keshni to'ldirilgan holatda tayyorlaydi.
AppData seedData(List<Tx> txs, {Set<String> dirty = const {}}) => AppData(
      accounts: [accNaqd, accKarta],
      categories: allCats,
      txs: {for (final t in txs) t.id: t},
      dirty: dirty,
      lastSync: '2026-12-01T00:00:00+00:00',
    );

Widget wrap(ProviderContainer c, Widget child) =>
    UncontrolledProviderScope(container: c, child: MaterialApp(home: child));
