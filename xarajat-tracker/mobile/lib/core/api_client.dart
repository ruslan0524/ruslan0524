import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../models/models.dart';

/// Token saqlash (testlarda xotiradagi variant bilan almashtiriladi).
abstract class TokenStorage {
  Future<String?> access();
  Future<String?> refresh();
  Future<void> save({required String access, required String refresh});
  Future<void> setAccess(String access);
  Future<void> clear();
}

class SecureTokenStorage implements TokenStorage {
  SecureTokenStorage([FlutterSecureStorage? s]) : _s = s ?? const FlutterSecureStorage();
  final FlutterSecureStorage _s;

  @override
  Future<String?> access() => _s.read(key: 'access_token');
  @override
  Future<String?> refresh() => _s.read(key: 'refresh_token');
  @override
  Future<void> save({required String access, required String refresh}) async {
    await _s.write(key: 'access_token', value: access);
    await _s.write(key: 'refresh_token', value: refresh);
  }

  @override
  Future<void> setAccess(String access) => _s.write(key: 'access_token', value: access);
  @override
  Future<void> clear() async {
    await _s.delete(key: 'access_token');
    await _s.delete(key: 'refresh_token');
  }
}

class MemoryTokenStorage implements TokenStorage {
  String? _a, _r;
  @override
  Future<String?> access() async => _a;
  @override
  Future<String?> refresh() async => _r;
  @override
  Future<void> save({required String access, required String refresh}) async {
    _a = access;
    _r = refresh;
  }

  @override
  Future<void> setAccess(String access) async => _a = access;
  @override
  Future<void> clear() async => _a = _r = null;
}

class SyncPullResult {
  const SyncPullResult({
    required this.serverTime,
    required this.accounts,
    required this.categories,
    required this.txs,
  });
  final String serverTime;
  final List<Account> accounts;
  final List<Category> categories;
  final List<Tx> txs;
}

class SyncPushResult {
  const SyncPushResult({required this.applied, required this.skipped});
  final Set<String> applied;
  final Set<String> skipped;
}

/// Server bilan muloqot interfeysi (testlarda soxtasi ishlatiladi).
abstract class Backend {
  Future<void> link(String code, {String? deviceName});
  Future<SyncPullResult> pull(String? since);
  Future<SyncPushResult> push(List<Tx> txs);
}

class ApiClient implements Backend {
  ApiClient({required this.storage, required String baseUrl, this.onAuthLost, Dio? dio})
      : _baseUrl = baseUrl,
        _dio = dio ?? Dio(BaseOptions(
          baseUrl: baseUrl,
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 20),
        )) {
    _dio.interceptors.add(InterceptorsWrapper(
      onRequest: (o, h) async {
        final t = await storage.access();
        if (t != null) o.headers['Authorization'] = 'Bearer $t';
        h.next(o);
      },
      onError: (e, h) async {
        final unauthorized = e.response?.statusCode == 401;
        final isAuthCall = e.requestOptions.path.startsWith('/auth/');
        if (!unauthorized || isAuthCall || e.requestOptions.extra['retried'] == true) {
          return h.next(e);
        }
        if (await _refreshAccess()) {
          final opts = e.requestOptions..extra['retried'] = true;
          try {
            return h.resolve(await _dio.fetch<dynamic>(opts));
          } on DioException catch (e2) {
            return h.next(e2);
          }
        }
        await storage.clear();
        onAuthLost?.call();
        h.next(e);
      },
    ));
  }

  final TokenStorage storage;
  final void Function()? onAuthLost;
  final String _baseUrl;
  final Dio _dio;

  Future<bool> _refreshAccess() async {
    final rt = await storage.refresh();
    if (rt == null) return false;
    try {
      final r = await Dio(BaseOptions(baseUrl: _baseUrl, connectTimeout: const Duration(seconds: 10)))
          .post<Map<String, dynamic>>('/auth/refresh', data: {'refresh_token': rt});
      await storage.setAccess(r.data!['access_token'] as String);
      return true;
    } on DioException {
      return false;
    }
  }

  @override
  Future<void> link(String code, {String? deviceName}) async {
    final r = await _dio.post<Map<String, dynamic>>(
      '/auth/link',
      data: {'code': code, 'device_name': ?deviceName},
    );
    await storage.save(access: r.data!['access_token'] as String, refresh: r.data!['refresh_token'] as String);
  }

  @override
  Future<SyncPullResult> pull(String? since) async {
    final r = await _dio.get<Map<String, dynamic>>('/sync', queryParameters: {'since': ?since});
    final j = r.data!;
    List<T> list<T>(String key, T Function(Map<String, dynamic>) f) =>
        [for (final x in j[key] as List) f(x as Map<String, dynamic>)];
    return SyncPullResult(
      serverTime: j['server_time'] as String,
      accounts: list('accounts', Account.fromJson),
      categories: list('categories', Category.fromJson),
      txs: list('transactions', Tx.fromJson),
    );
  }

  @override
  Future<SyncPushResult> push(List<Tx> txs) async {
    final r = await _dio.post<Map<String, dynamic>>('/sync', data: {
      'transactions': [for (final t in txs) t.toJson()..remove('created_at')],
    });
    final j = r.data!;
    return SyncPushResult(
      applied: {for (final id in j['applied'] as List) id as String},
      skipped: {for (final id in j['skipped'] as List) id as String},
    );
  }
}
