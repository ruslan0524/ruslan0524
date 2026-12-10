import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

import '../core/api_client.dart';
import '../core/config.dart';
import '../core/local_store.dart';
import '../models/models.dart';

// ---------------------------------------------------------------- infra

/// `main()` da SharedPreferences bilan override qilinadi.
final prefsProvider = Provider<SharedPreferences>((ref) => throw UnimplementedError('prefsProvider override kerak'));

final localStoreProvider = Provider<LocalStore>((ref) => LocalStore(ref.watch(prefsProvider)));

final tokenStorageProvider = Provider<TokenStorage>((ref) => SecureTokenStorage());

/// Server manzili: foydalanuvchi kiritgani (telefonda saqlanadi) yoki `--dart-define` dagi standart.
class ServerUrlNotifier extends Notifier<String> {
  static const _key = 'server_url';

  @override
  String build() => ref.read(prefsProvider).getString(_key) ?? apiBaseUrl;

  /// Yaroqsiz manzilda `false` qaytaradi va hech narsani o'zgartirmaydi.
  Future<bool> set(String raw) async {
    final url = normalizeServerUrl(raw);
    if (url == null) return false;
    state = url;
    await ref.read(prefsProvider).setString(_key, url);
    return true;
  }
}

final serverUrlProvider = NotifierProvider<ServerUrlNotifier, String>(ServerUrlNotifier.new);

final backendProvider = Provider<Backend>((ref) => ApiClient(
      storage: ref.watch(tokenStorageProvider),
      baseUrl: ref.watch(serverUrlProvider),
      // Refresh token ham yaroqsiz bo'lsa — qayta kirish kerak.
      onAuthLost: () => ref.read(authProvider.notifier).markLoggedOut(),
    ));

// ---------------------------------------------------------------- auth

class AuthNotifier extends AsyncNotifier<bool> {
  @override
  Future<bool> build() async => (await ref.read(tokenStorageProvider).refresh()) != null;

  /// Botdagi `/link` kodi bilan kirish.
  Future<void> link(String code) async {
    await ref.read(backendProvider).link(code.trim(), deviceName: 'mobile');
    state = const AsyncData(true);
  }

  void markLoggedOut() => state = const AsyncData(false);

  Future<void> logout() async {
    await ref.read(tokenStorageProvider).clear();
    await ref.read(localStoreProvider).clear();
    state = const AsyncData(false);
  }
}

final authProvider = AsyncNotifierProvider<AuthNotifier, bool>(AuthNotifier.new);

// ---------------------------------------------------------------- sync status

class SyncStatus {
  const SyncStatus({this.syncing = false, this.error});
  final bool syncing;
  final String? error;
}

class SyncStatusNotifier extends Notifier<SyncStatus> {
  @override
  SyncStatus build() => const SyncStatus();
  void set(SyncStatus s) => state = s;
}

final syncStatusProvider = NotifierProvider<SyncStatusNotifier, SyncStatus>(SyncStatusNotifier.new);

// ---------------------------------------------------------------- data

class DataNotifier extends AsyncNotifier<AppData> {
  static const _uuid = Uuid();
  Future<void>? _inFlight;
  bool _again = false;

  @override
  Future<AppData> build() async {
    final loggedIn = await ref.watch(authProvider.future);
    final data = loggedIn ? ref.read(localStoreProvider).load() : AppData.empty;
    if (loggedIn) Future.microtask(sync);
    return data;
  }

  AppData get _cur => state.value ?? AppData.empty;

  Future<void> _commit(AppData d) async {
    if (!ref.mounted) return; // provider yopilgan (masalan, chiqish) — orqa fondagi ish tashlab yuboriladi
    state = AsyncData(d);
    await ref.read(localStoreProvider).save(d);
  }

  Future<void> _put(Tx tx) async {
    final d = _cur;
    await _commit(d.copyWith(txs: {...d.txs, tx.id: tx}, dirty: {...d.dirty, tx.id}));
    unawaited(sync());
  }

  Future<String> addTx({
    required String type,
    required double amount,
    required String accountId,
    required String categoryId,
    String? note,
    DateTime? occurredAt,
  }) async {
    final now = DateTime.now().toUtc();
    final acc = _cur.account(accountId);
    final tx = Tx(
      id: _uuid.v4(),
      accountId: accountId,
      categoryId: categoryId,
      type: type,
      amount: amount,
      currency: acc?.currency ?? 'UZS',
      note: (note == null || note.trim().isEmpty) ? null : note.trim(),
      occurredAt: (occurredAt ?? now).toUtc(),
      createdAt: now,
      updatedAt: now,
    );
    await _put(tx);
    return tx.id;
  }

  Future<void> updateTx(Tx tx) => _put(tx.copyWith(updatedAt: DateTime.now().toUtc()));

  Future<void> deleteTx(String id) async {
    final tx = _cur.txs[id];
    if (tx == null) return;
    final now = DateTime.now().toUtc();
    await _put(tx.copyWith(deletedAt: now, updatedAt: now));
  }

  Future<void> restoreTx(String id) async {
    final tx = _cur.txs[id];
    if (tx == null) return;
    await _put(tx.copyWith(clearDeleted: true, updatedAt: DateTime.now().toUtc()));
  }

  /// Avval yuborilmaganlarni yuboradi, keyin serverdagi yangiliklarni oladi.
  ///
  /// Sinxronlash allaqachon ketayotgan bo'lsa, o'sha jarayonni kutadi va u tugagach
  /// (yangi o'zgarishlar uchun) yana bir marta ishlaydi — hech narsa yuborilmay qolmaydi.
  Future<void> sync() {
    if (state.value == null) return Future.value();
    if (_inFlight != null) {
      _again = true;
      return _inFlight!;
    }
    return _inFlight = _runSync().whenComplete(() => _inFlight = null);
  }

  Future<void> _runSync() async {
    final status = ref.read(syncStatusProvider.notifier)..set(const SyncStatus(syncing: true));
    do {
      _again = false;
      try {
        await _syncOnce();
        if (!ref.mounted) return;
        status.set(const SyncStatus());
      } catch (e) {
        if (!ref.mounted) return;
        // Oflayn bo'lish normal holat: o'zgarishlar dirty bo'lib qoladi, keyin yuboriladi.
        status.set(SyncStatus(error: 'Sinxronlanmadi: ${_short(e)}'));
        return;
      }
    } while (_again);
  }

  Future<void> _syncOnce() async {
    final backend = ref.read(backendProvider);

    // 1) push
    final pushed = <String, DateTime>{
      for (final id in _cur.dirty)
        if (_cur.txs[id] != null) id: _cur.txs[id]!.updatedAt,
    };
    if (pushed.isNotEmpty) {
      await backend.push([for (final id in pushed.keys) _cur.txs[id]!]);
      // Yuborish paytida o'zgartirilganlari dirty bo'lib qoladi.
      final d = _cur;
      final stillDirty = {
        for (final id in d.dirty)
          if (!(pushed.containsKey(id) && d.txs[id]?.updatedAt == pushed[id])) id,
      };
      await _commit(d.copyWith(dirty: stillDirty));
    }

    // 2) pull
    final r = await backend.pull(_cur.lastSync);
    final d = _cur;
    final txs = {...d.txs};
    for (final remote in r.txs) {
      final local = txs[remote.id];
      final keepLocal = local != null && d.dirty.contains(remote.id) && local.updatedAt.isAfter(remote.updatedAt);
      if (!keepLocal) txs[remote.id] = remote;
    }
    final accounts = {for (final a in d.accounts) a.id: a, for (final a in r.accounts) a.id: a};
    final cats = {for (final c in d.categories) c.id: c, for (final c in r.categories) c.id: c};
    await _commit(AppData(
      accounts: accounts.values.toList(),
      categories: cats.values.toList(),
      txs: txs,
      dirty: d.dirty,
      lastSync: r.serverTime,
    ));
  }

  String _short(Object e) => e.toString().split('\n').first;
}

final dataProvider = AsyncNotifierProvider<DataNotifier, AppData>(DataNotifier.new);

/// Yuklanguncha bo'sh holat qaytaradi — vidjetlar uchun qulay.
final appDataProvider = Provider<AppData>((ref) => ref.watch(dataProvider).value ?? AppData.empty);
