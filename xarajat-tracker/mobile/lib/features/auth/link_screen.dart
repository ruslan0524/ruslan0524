import 'package:dio/dio.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../providers/providers.dart';

/// Botdagi `/link` buyrug'i bergan 6 xonali kod bilan kirish.
class LinkScreen extends ConsumerStatefulWidget {
  const LinkScreen({super.key});

  @override
  ConsumerState<LinkScreen> createState() => _LinkScreenState();
}

class _LinkScreenState extends ConsumerState<LinkScreen> {
  final _code = TextEditingController();
  late final _server = TextEditingController(text: ref.read(serverUrlProvider));
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _code.dispose();
    _server.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final code = _code.text.trim();
    if (code.length != 6) {
      setState(() => _error = '6 xonali kodni kiriting');
      return;
    }
    if (!await ref.read(serverUrlProvider.notifier).set(_server.text)) {
      setState(() => _error = 'Server manzili noto\'g\'ri. Masalan: 192.168.1.10:8000');
      return;
    }
    _server.text = ref.read(serverUrlProvider);
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await ref.read(authProvider.notifier).link(code);
    } on DioException catch (e) {
      final detail = e.response?.data;
      setState(() => _error = e.response?.statusCode == 400
          ? (detail is Map && detail['detail'] is String ? detail['detail'] as String : 'Kod noto\'g\'ri')
          : 'Serverga ulanib bo\'lmadi:\n${ref.read(serverUrlProvider)}\n${_hint(e)}');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  /// Xatoning aniq sababini tushuntiradi (timeout va rad etilgan ulanish har xil muammo).
  String _hint(DioException e) => switch (e.type) {
        DioExceptionType.connectionTimeout ||
        DioExceptionType.sendTimeout ||
        DioExceptionType.receiveTimeout =>
          'Javob kelmadi (timeout). Odatda Windows xavfsizlik devori 8000-portni '
              'to\'sib turibdi yoki telefon boshqa tarmoqda.',
        DioExceptionType.connectionError =>
          'Ulanish bo\'lmadi. API ishlamayapti, manzil xato yoki telefon boshqa tarmoqda.',
        _ => e.message ?? 'Noma\'lum xato',
      };

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 400),
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.all(24),
              children: [
                const Icon(Icons.account_balance_wallet_outlined, size: 64),
                const SizedBox(height: 16),
                Text('Xarajat tracker',
                    textAlign: TextAlign.center, style: Theme.of(context).textTheme.headlineMedium),
                const SizedBox(height: 8),
                const Text(
                  'Telegram botda /link buyrug\'ini yuboring va kelgan 6 xonali kodni shu yerga kiriting.',
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 24),
                TextField(
                  key: const Key('serverField'),
                  controller: _server,
                  keyboardType: TextInputType.url,
                  autocorrect: false,
                  decoration: const InputDecoration(
                    labelText: 'Server manzili',
                    hintText: '192.168.1.10:8000',
                    border: OutlineInputBorder(),
                    prefixIcon: Icon(Icons.dns_outlined),
                  ),
                ),
                const SizedBox(height: 16),
                TextField(
                  key: const Key('codeField'),
                  controller: _code,
                  keyboardType: TextInputType.number,
                  textAlign: TextAlign.center,
                  maxLength: 6,
                  inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(letterSpacing: 8),
                  decoration: InputDecoration(
                    border: const OutlineInputBorder(),
                    errorText: _error,
                    errorMaxLines: 8,
                    counterText: '',
                  ),
                  onSubmitted: (_) => _submit(),
                ),
                const SizedBox(height: 16),
                FilledButton(
                  key: const Key('linkButton'),
                  onPressed: _busy ? null : _submit,
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: _busy
                        ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Text('Ulash'),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
