import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:xarajat_tracker/app.dart';
import 'package:xarajat_tracker/features/add_edit/tx_form_screen.dart';
import 'package:xarajat_tracker/features/history/history_screen.dart';
import 'package:xarajat_tracker/features/home/home_screen.dart';
import 'package:xarajat_tracker/features/stats/stats_screen.dart';
import 'package:xarajat_tracker/models/models.dart';
import 'package:xarajat_tracker/providers/providers.dart';

import 'helpers.dart';

AppData _seed() {
  final now = DateTime.now();
  return seedData([
    mkTx('1', type: income, amount: 1200000, account: 'a-karta', category: 'c-inc', at: now),
    mkTx('2', type: expense, amount: 25000, account: 'a-karta', note: 'tushlik', at: now),
    mkTx('3', type: expense, amount: 10000, category: 'c-trans', at: now),
    mkTx('4', type: expense, amount: 5000, at: now.subtract(const Duration(days: 40))),
  ]);
}

String _text(WidgetTester t, String key) {
  final w = t.widget(find.byKey(Key(key))) as Text;
  return w.data ?? w.textSpan!.toPlainText();
}

Future<ProviderContainer> _ready(WidgetTester t, {AppData? seed, FakeBackend? backend}) async {
  final c = await makeContainer(backend: backend ?? FakeBackend(), seed: seed ?? _seed());
  addTearDown(c.dispose);
  await c.read(dataProvider.future);
  return c;
}

void main() {
  setUp(() => TestWidgetsFlutterBinding.ensureInitialized());

  testWidgets('Asosiy ekran: balans, naqd/karta va bugungi xarajat', (t) async {
    final c = await _ready(t);
    await t.pumpWidget(wrap(c, HomeScreen(onSeeAll: () {})));
    await t.pumpAndSettle();

    // karta: 1 200 000 - 25 000; naqd: -10 000 - 5 000; jami: 1 160 000
    expect(_text(t, 'balance_karta'), '1 175 000 UZS');
    expect(_text(t, 'balance_naqd'), '−15 000 UZS');
    expect(_text(t, 'totalBalance'), '1 160 000 UZS');
    expect(_text(t, 'todayExpense'), '35 000 UZS');
    // oxirgi amallar ekrandan pastda (lazy ro'yxat) — pastga suramiz
    await t.scrollUntilVisible(find.text('tushlik'), 300, scrollable: find.byType(Scrollable).first);
    expect(find.text('tushlik'), findsOneWidget);
  });

  testWidgets('Tarix: filter va o\'chirish (swipe)', (t) async {
    final c = await _ready(t);
    await t.pumpWidget(wrap(c, const HistoryScreen()));
    await t.pumpAndSettle();
    expect(find.text('tushlik'), findsOneWidget);
    expect(find.text('Daromad'), findsWidgets);

    await t.tap(find.byKey(const Key('type_income')));
    await t.pumpAndSettle();
    expect(find.text('tushlik'), findsNothing);
    expect(find.textContaining('+1 200 000'), findsOneWidget);

    await t.tap(find.byKey(const Key('type_all')));
    await t.pumpAndSettle();
    await t.drag(find.text('tushlik'), const Offset(-600, 0));
    await t.pumpAndSettle();
    expect(find.text('tushlik'), findsNothing);
    expect(c.read(appDataProvider).txs['2']!.isDeleted, isTrue);
    expect(find.text('Qaytarish'), findsOneWidget);

    await t.tap(find.text('Qaytarish'));
    await t.pumpAndSettle();
    expect(c.read(appDataProvider).txs['2']!.isDeleted, isFalse);
  });

  testWidgets('Qo\'shish formasi: tekshiruv va saqlash', (t) async {
    final c = await _ready(t, seed: seedData([]));
    await t.pumpWidget(wrap(c, const TxFormScreen()));
    await t.pumpAndSettle();

    await t.tap(find.byKey(const Key('saveButton')));
    await t.pump();
    expect(find.text('Summani to\'g\'ri kiriting'), findsOneWidget);

    await t.enterText(find.byKey(const Key('amountField')), '25 000');
    await t.tap(find.byKey(const Key('saveButton')));
    await t.pump();
    expect(find.text('Hisob va kategoriyani tanlang'), findsOneWidget);

    await t.tap(find.byKey(const Key('cat_oziq-ovqat')));
    await t.enterText(find.byKey(const Key('noteField')), 'tushlik');
    await t.pump();
    await t.tap(find.text('Karta'));
    await t.pump();
    await t.tap(find.byKey(const Key('saveButton')));
    await t.pumpAndSettle();

    final txs = c.read(appDataProvider).txs.values.toList();
    expect(txs.length, 1);
    expect(txs.single.amount, 25000);
    expect(txs.single.type, expense);
    expect(txs.single.accountId, 'a-karta');
    expect(txs.single.categoryId, 'c-food');
    expect(txs.single.note, 'tushlik');
  });

  testWidgets('Qo\'shish formasi: kirim turida faqat kirim kategoriyalari', (t) async {
    final c = await _ready(t, seed: seedData([]));
    await t.pumpWidget(wrap(c, const TxFormScreen()));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('cat_transport')), findsOneWidget);
    expect(find.byKey(const Key('cat_daromad')), findsNothing);

    await t.tap(find.text('Kirim'));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('cat_transport')), findsNothing);
    expect(find.byKey(const Key('cat_daromad')), findsOneWidget);
  });

  testWidgets('Tahrirlash: mavjud qiymatlar to\'ldiriladi va o\'zgartirib saqlanadi', (t) async {
    final c = await _ready(t);
    await t.pumpWidget(wrap(c, const TxFormScreen(txId: '2')));
    await t.pumpAndSettle();
    expect(find.widgetWithText(TextField, '25000'), findsOneWidget);
    expect(find.widgetWithText(TextField, 'tushlik'), findsOneWidget);

    await t.enterText(find.byKey(const Key('amountField')), '30000');
    await t.tap(find.byKey(const Key('cat_transport')));
    await t.tap(find.byKey(const Key('saveButton')));
    await t.pumpAndSettle();

    final tx = c.read(appDataProvider).txs['2']!;
    expect(tx.amount, 30000);
    expect(tx.categoryId, 'c-trans');
    expect(c.read(appDataProvider).txs.length, 4, reason: 'yangi yozuv emas, tahrir');
  });

  testWidgets('Statistika: oylik jami va oy almashtirish', (t) async {
    final c = await _ready(t);
    await t.pumpWidget(wrap(c, const StatsScreen()));
    await t.pumpAndSettle();

    expect(_text(t, 'statIncome'), '1 200 000 UZS');
    expect(_text(t, 'statExpense'), '35 000 UZS');
    expect(_text(t, 'statNet'), '1 165 000 UZS');
    expect(find.textContaining('Oziq-ovqat', skipOffstage: false), findsWidgets);

    await t.tap(find.byKey(const Key('prevMonth')));
    await t.pumpAndSettle();
    expect(_text(t, 'statIncome'), '0 UZS');
  });

  testWidgets('Router: kirmagan foydalanuvchi /link ekraniga yo\'naltiriladi', (t) async {
    final c = await makeContainer(loggedIn: false);
    addTearDown(c.dispose);
    await t.pumpWidget(UncontrolledProviderScope(container: c, child: const XarajatApp()));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('codeField')), findsOneWidget);

    await t.enterText(find.byKey(const Key('serverField')), '192.168.1.5:8000/');
    await t.enterText(find.byKey(const Key('codeField')), '123456');
    await t.tap(find.byKey(const Key('linkButton')));
    await t.pumpAndSettle();
    // Kirdi: asosiy ekran (pastki navigatsiya) ko'rinadi
    expect(find.byKey(const Key('addButton')), findsOneWidget);
    expect(find.byKey(const Key('codeField')), findsNothing);
    // Manzil tozalanib, telefonda saqlandi
    expect(c.read(serverUrlProvider), 'http://192.168.1.5:8000');
    expect(c.read(prefsProvider).getString('server_url'), 'http://192.168.1.5:8000');
  });

  testWidgets('Kirish: yaroqsiz server manzili xato beradi va ulanmaydi', (t) async {
    final backend = FakeBackend();
    final c = await makeContainer(backend: backend, loggedIn: false);
    addTearDown(c.dispose);
    await t.pumpWidget(UncontrolledProviderScope(container: c, child: const XarajatApp()));
    await t.pumpAndSettle();

    await t.enterText(find.byKey(const Key('serverField')), 'http://');
    await t.enterText(find.byKey(const Key('codeField')), '123456');
    await t.tap(find.byKey(const Key('linkButton')));
    await t.pumpAndSettle();
    expect(find.textContaining('Server manzili noto'), findsOneWidget);
    expect(backend.linkedCode, isNull);
  });
}
