// Haqiqiy backend bilan shartnoma testi. Oddiy `flutter test` da o'tkazib yuboriladi.
//
// Ishga tushirish (backend ishlayotgan bo'lishi va bot /link kodi kerak):
//   LIVE_API_URL=http://localhost:8000 LIVE_CODE=123456 flutter test test/live_backend_test.dart
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:xarajat_tracker/core/api_client.dart';
import 'package:xarajat_tracker/models/models.dart';

void main() {
  final url = Platform.environment['LIVE_API_URL'];
  final code = Platform.environment['LIVE_CODE'];
  final skip = (url == null || code == null) ? 'LIVE_API_URL va LIVE_CODE berilmagan' : false;

  test('link -> pull -> push -> pull (ApiClient va server JSON mosligi)', () async {
    final tokens = MemoryTokenStorage();
    final api = ApiClient(storage: tokens, baseUrl: url!);

    await api.link(code!, deviceName: 'flutter-test');
    expect(await tokens.access(), isNotNull);
    expect(await tokens.refresh(), isNotNull);

    final first = await api.pull(null);
    expect(first.accounts.map((a) => a.type).toSet(), {'naqd', 'karta'});
    expect(first.categories.map((c) => c.slug), containsAll(['oziq-ovqat', 'transport', 'oqish', 'uy-rozgor', 'shaxsiy', 'daromad', 'boshqa']));

    final now = DateTime.now().toUtc();
    final tx = Tx(
      id: '11111111-2222-4333-8444-555555555555',
      accountId: first.accounts.firstWhere((a) => a.type == 'karta').id,
      categoryId: first.categories.firstWhere((c) => c.slug == 'oziq-ovqat').id,
      type: expense,
      amount: 25000,
      currency: 'UZS',
      note: 'tushlik',
      occurredAt: now,
      createdAt: now,
      updatedAt: now,
    );
    final pushed = await api.push([tx]);
    expect(pushed.applied, {tx.id});

    final second = await api.pull(first.serverTime);
    final got = second.txs.singleWhere((t) => t.id == tx.id);
    expect(got.amount, 25000);
    expect(got.note, 'tushlik');
    expect(got.accountId, tx.accountId);

    // O'chirish ham sync orqali o'tadi
    final later = now.add(const Duration(seconds: 5));
    final del = tx.copyWith(deletedAt: later, updatedAt: later);
    expect((await api.push([del])).applied, {tx.id});
    final third = await api.pull(second.serverTime);
    expect(third.txs.singleWhere((t) => t.id == tx.id).isDeleted, isTrue);
  }, skip: skip);

  test('noto\'g\'ri kod DioException beradi', () async {
    final api = ApiClient(storage: MemoryTokenStorage(), baseUrl: url!);
    await expectLater(api.link('000000'), throwsA(isA<Exception>()));
  }, skip: skip);
}
