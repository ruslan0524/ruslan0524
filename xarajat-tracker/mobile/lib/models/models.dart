/// Backend (`backend/app/core/schemas.py`) bilan mos modellar.
/// Summalar serverda satr ("25000.00"), ilovada `double` (UZS uchun yetarli).
library;

double _num(Object? v) => v is num ? v.toDouble() : double.parse(v.toString());
DateTime? _dt(Object? v) => v == null ? null : DateTime.parse(v as String).toUtc();

const expense = 'expense';
const income = 'income';

class Account {
  const Account({
    required this.id,
    required this.type,
    required this.name,
    required this.currency,
    required this.openingBalance,
  });

  final String id;
  final String type; // 'naqd' | 'karta'
  final String name;
  final String currency;
  final double openingBalance;

  factory Account.fromJson(Map<String, dynamic> j) => Account(
        id: j['id'] as String,
        type: j['type'] as String,
        name: j['name'] as String,
        currency: j['currency'] as String,
        openingBalance: _num(j['opening_balance'] ?? 0),
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'type': type,
        'name': name,
        'currency': currency,
        'opening_balance': openingBalance,
      };
}

class Category {
  const Category({required this.id, required this.slug, required this.name, required this.kind, this.icon});

  final String id;
  final String slug;
  final String name;
  final String kind; // 'expense' | 'income' | 'both'
  final String? icon;

  bool allows(String txType) => kind == 'both' || kind == txType;

  factory Category.fromJson(Map<String, dynamic> j) => Category(
        id: j['id'] as String,
        slug: j['slug'] as String,
        name: j['name'] as String,
        kind: j['kind'] as String,
        icon: j['icon'] as String?,
      );

  Map<String, dynamic> toJson() => {'id': id, 'slug': slug, 'name': name, 'kind': kind, 'icon': icon};
}

class Tx {
  const Tx({
    required this.id,
    required this.accountId,
    required this.categoryId,
    required this.type,
    required this.amount,
    required this.currency,
    required this.occurredAt,
    required this.createdAt,
    required this.updatedAt,
    this.note,
    this.deletedAt,
  });

  final String id;
  final String accountId;
  final String categoryId;
  final String type; // expense | income
  final double amount;
  final String currency;
  final String? note;
  final DateTime occurredAt; // UTC
  final DateTime createdAt;
  final DateTime updatedAt;
  final DateTime? deletedAt;

  bool get isExpense => type == expense;
  bool get isDeleted => deletedAt != null;

  Tx copyWith({
    String? accountId,
    String? categoryId,
    String? type,
    double? amount,
    String? note,
    DateTime? occurredAt,
    DateTime? updatedAt,
    DateTime? deletedAt,
    bool clearDeleted = false,
  }) =>
      Tx(
        id: id,
        accountId: accountId ?? this.accountId,
        categoryId: categoryId ?? this.categoryId,
        type: type ?? this.type,
        amount: amount ?? this.amount,
        currency: currency,
        note: note ?? this.note,
        occurredAt: occurredAt ?? this.occurredAt,
        createdAt: createdAt,
        updatedAt: updatedAt ?? this.updatedAt,
        deletedAt: clearDeleted ? null : (deletedAt ?? this.deletedAt),
      );

  factory Tx.fromJson(Map<String, dynamic> j) => Tx(
        id: j['id'] as String,
        accountId: j['account_id'] as String,
        categoryId: j['category_id'] as String,
        type: j['type'] as String,
        amount: _num(j['amount']),
        currency: (j['currency'] as String?) ?? 'UZS',
        note: j['note'] as String?,
        occurredAt: _dt(j['occurred_at'])!,
        createdAt: _dt(j['created_at'] ?? j['occurred_at'])!,
        updatedAt: _dt(j['updated_at'])!,
        deletedAt: _dt(j['deleted_at']),
      );

  /// `POST /sync` va lokal saqlash uchun.
  Map<String, dynamic> toJson() => {
        'id': id,
        'account_id': accountId,
        'category_id': categoryId,
        'type': type,
        'amount': amount.toStringAsFixed(2),
        'currency': currency,
        'note': note,
        'occurred_at': occurredAt.toIso8601String(),
        'created_at': createdAt.toIso8601String(),
        'updated_at': updatedAt.toIso8601String(),
        'deleted_at': deletedAt?.toIso8601String(),
      };
}

/// Ilovaning lokal holati (oflayn kesh + yuborilmagan o'zgarishlar).
class AppData {
  const AppData({
    required this.accounts,
    required this.categories,
    required this.txs,
    required this.dirty,
    this.lastSync,
  });

  static const empty = AppData(accounts: [], categories: [], txs: {}, dirty: {});

  final List<Account> accounts;
  final List<Category> categories;
  final Map<String, Tx> txs; // o'chirilganlar ham (sync uchun)
  final Set<String> dirty; // serverga hali yuborilmagan tranzaksiya id'lari
  final String? lastSync; // serverning `server_time` qiymati (o'zgartirilmagan satr)

  Iterable<Tx> get activeTxs => txs.values.where((t) => !t.isDeleted);

  Category? category(String id) {
    for (final c in categories) {
      if (c.id == id) return c;
    }
    return null;
  }

  Account? account(String id) {
    for (final a in accounts) {
      if (a.id == id) return a;
    }
    return null;
  }

  AppData copyWith({
    List<Account>? accounts,
    List<Category>? categories,
    Map<String, Tx>? txs,
    Set<String>? dirty,
    String? lastSync,
  }) =>
      AppData(
        accounts: accounts ?? this.accounts,
        categories: categories ?? this.categories,
        txs: txs ?? this.txs,
        dirty: dirty ?? this.dirty,
        lastSync: lastSync ?? this.lastSync,
      );

  Map<String, dynamic> toJson() => {
        'accounts': accounts.map((a) => a.toJson()).toList(),
        'categories': categories.map((c) => c.toJson()).toList(),
        'txs': txs.values.map((t) => t.toJson()).toList(),
        'dirty': dirty.toList(),
        'last_sync': lastSync,
      };

  factory AppData.fromJson(Map<String, dynamic> j) => AppData(
        accounts: [for (final a in j['accounts'] as List) Account.fromJson(a as Map<String, dynamic>)],
        categories: [for (final c in j['categories'] as List) Category.fromJson(c as Map<String, dynamic>)],
        txs: {
          for (final t in j['txs'] as List) (t as Map<String, dynamic>)['id'] as String: Tx.fromJson(t),
        },
        dirty: {for (final id in j['dirty'] as List) id as String},
        lastSync: j['last_sync'] as String?,
      );
}
