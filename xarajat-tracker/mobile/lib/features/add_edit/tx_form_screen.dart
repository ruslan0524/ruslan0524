import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/format.dart';
import '../../models/models.dart';
import '../../providers/providers.dart';
import '../../widgets/tx_tile.dart';

/// Yangi amal qo'shish ([txId] == null) yoki mavjudini tahrirlash.
class TxFormScreen extends ConsumerStatefulWidget {
  const TxFormScreen({super.key, this.txId});
  final String? txId;

  @override
  ConsumerState<TxFormScreen> createState() => _TxFormScreenState();
}

class _TxFormScreenState extends ConsumerState<TxFormScreen> {
  final _amount = TextEditingController();
  final _note = TextEditingController();
  String _type = expense;
  String? _accountId;
  String? _categoryId;
  late DateTime _date; // lokal sana+vaqt
  Tx? _existing;
  String? _error;

  @override
  void initState() {
    super.initState();
    _date = DateTime.now();
    final id = widget.txId;
    if (id != null) {
      final tx = ref.read(appDataProvider).txs[id];
      if (tx != null && !tx.isDeleted) {
        _existing = tx;
        _type = tx.type;
        _accountId = tx.accountId;
        _categoryId = tx.categoryId;
        _date = tx.occurredAt.toLocal();
        _amount.text = tx.amount == tx.amount.truncateToDouble() ? tx.amount.toStringAsFixed(0) : tx.amount.toString();
        _note.text = tx.note ?? '';
      }
    }
  }

  @override
  void dispose() {
    _amount.dispose();
    _note.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _date,
      firstDate: DateTime(2020),
      lastDate: DateTime.now().add(const Duration(days: 1)),
    );
    if (picked != null) {
      setState(() => _date = DateTime(picked.year, picked.month, picked.day, _date.hour, _date.minute));
    }
  }

  Future<void> _save() async {
    final amount = parseAmount(_amount.text);
    if (amount == null || amount <= 0) {
      setState(() => _error = 'Summani to\'g\'ri kiriting');
      return;
    }
    if (_accountId == null || _categoryId == null) {
      setState(() => _error = 'Hisob va kategoriyani tanlang');
      return;
    }
    final notifier = ref.read(dataProvider.notifier);
    final ex = _existing;
    if (ex == null) {
      await notifier.addTx(
        type: _type,
        amount: amount,
        accountId: _accountId!,
        categoryId: _categoryId!,
        note: _note.text,
        occurredAt: _date,
      );
    } else {
      final note = _note.text.trim();
      await notifier.updateTx(Tx(
        id: ex.id,
        accountId: _accountId!,
        categoryId: _categoryId!,
        type: _type,
        amount: amount,
        currency: ref.read(appDataProvider).account(_accountId!)?.currency ?? ex.currency,
        note: note.isEmpty ? null : note,
        occurredAt: _date.toUtc(),
        createdAt: ex.createdAt,
        updatedAt: ex.updatedAt,
      ));
    }
    if (mounted) Navigator.of(context).pop();
  }

  Future<void> _delete() async {
    final id = _existing!.id;
    final notifier = ref.read(dataProvider.notifier);
    final messenger = ScaffoldMessenger.of(context);
    await notifier.deleteTx(id);
    messenger
      ..clearSnackBars()
      ..showSnackBar(SnackBar(
        content: const Text('Amal o\'chirildi'),
        action: SnackBarAction(label: 'Qaytarish', onPressed: () => notifier.restoreTx(id)),
      ));
    if (mounted) Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final d = ref.watch(appDataProvider);
    final editing = _existing != null;
    final cats = d.categories.where((c) => c.allows(_type)).toList();
    // Tur o'zgarganda mos kelmaydigan kategoriyani tashlab yuboramiz.
    if (_categoryId != null && !cats.any((c) => c.id == _categoryId)) _categoryId = null;
    _accountId ??= d.accounts.isNotEmpty ? d.accounts.first.id : null;

    return Scaffold(
      appBar: AppBar(
        title: Text(editing ? 'Amalni tahrirlash' : 'Yangi amal'),
        actions: [
          if (editing)
            IconButton(key: const Key('deleteButton'), icon: const Icon(Icons.delete_outline), onPressed: _delete),
        ],
      ),
      body: d.accounts.isEmpty
          ? const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text('Hisoblar hali yuklanmadi. Internetga ulanib, bosh ekranda sinxronlang.',
                    textAlign: TextAlign.center),
              ),
            )
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                SegmentedButton<String>(
                  key: const Key('typeToggle'),
                  segments: const [
                    ButtonSegment(value: expense, label: Text('Chiqim'), icon: Icon(Icons.arrow_downward)),
                    ButtonSegment(value: income, label: Text('Kirim'), icon: Icon(Icons.arrow_upward)),
                  ],
                  selected: {_type},
                  onSelectionChanged: (s) => setState(() => _type = s.first),
                ),
                const SizedBox(height: 16),
                TextField(
                  key: const Key('amountField'),
                  controller: _amount,
                  autofocus: !editing,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[0-9 .,]'))],
                  style: Theme.of(context).textTheme.headlineSmall,
                  decoration: InputDecoration(
                    labelText: 'Summa',
                    suffixText: d.account(_accountId ?? '')?.currency ?? 'UZS',
                    border: const OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 16),
                Text('Hisob', style: Theme.of(context).textTheme.labelLarge),
                const SizedBox(height: 8),
                SegmentedButton<String>(
                  key: const Key('accountToggle'),
                  segments: [
                    for (final a in d.accounts)
                      ButtonSegment(
                        value: a.id,
                        label: Text(a.name),
                        icon: Icon(a.type == 'karta' ? Icons.credit_card : Icons.payments_outlined),
                      ),
                  ],
                  selected: {_accountId!},
                  onSelectionChanged: (s) => setState(() => _accountId = s.first),
                ),
                const SizedBox(height: 16),
                Text('Kategoriya', style: Theme.of(context).textTheme.labelLarge),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  children: [
                    for (final c in cats)
                      ChoiceChip(
                        key: Key('cat_${c.slug}'),
                        avatar: Text(c.icon ?? ''),
                        label: Text(c.name),
                        selected: _categoryId == c.id,
                        selectedColor: categoryColor(c.slug).withValues(alpha: 0.25),
                        onSelected: (_) => setState(() => _categoryId = c.id),
                      ),
                  ],
                ),
                const SizedBox(height: 16),
                TextField(
                  key: const Key('noteField'),
                  controller: _note,
                  decoration: const InputDecoration(labelText: 'Izoh (ixtiyoriy)', border: OutlineInputBorder()),
                ),
                const SizedBox(height: 12),
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.event),
                  title: Text('${fmtDay(_date, DateTime.now())}, ${fmtTime(_date)}'),
                  trailing: const Icon(Icons.edit_calendar_outlined),
                  onTap: _pickDate,
                ),
                if (_error != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
                  ),
                const SizedBox(height: 16),
                FilledButton(
                  key: const Key('saveButton'),
                  onPressed: _save,
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text(editing ? 'Saqlash' : 'Qo\'shish'),
                  ),
                ),
              ],
            ),
    );
  }
}
