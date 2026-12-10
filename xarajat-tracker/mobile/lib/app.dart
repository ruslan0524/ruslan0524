import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'features/add_edit/tx_form_screen.dart';
import 'features/auth/link_screen.dart';
import 'features/shell/shell_screen.dart';
import 'providers/providers.dart';

final routerProvider = Provider<GoRouter>((ref) {
  // Auth holati o'zgarganda router qayta tekshiradi (redirect).
  final refresh = ValueNotifier<int>(0);
  ref.listen(authProvider, (_, _) => refresh.value++);
  ref.onDispose(refresh.dispose);

  return GoRouter(
    refreshListenable: refresh,
    redirect: (context, state) {
      final auth = ref.read(authProvider);
      if (auth.isLoading) return null;
      final loggedIn = auth.value ?? false;
      final atLink = state.matchedLocation == '/link';
      if (!loggedIn) return atLink ? null : '/link';
      return atLink ? '/' : null;
    },
    routes: [
      GoRoute(path: '/', builder: (_, _) => const ShellScreen()),
      GoRoute(path: '/link', builder: (_, _) => const LinkScreen()),
      GoRoute(path: '/tx/new', builder: (_, _) => const TxFormScreen()),
      GoRoute(path: '/tx/:id', builder: (_, s) => TxFormScreen(txId: s.pathParameters['id'])),
    ],
  );
});

class XarajatApp extends ConsumerWidget {
  const XarajatApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final auth = ref.watch(authProvider);
    if (auth.isLoading) {
      return const MaterialApp(home: Scaffold(body: Center(child: CircularProgressIndicator())));
    }
    return MaterialApp.router(
      title: 'Xarajat tracker',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF00796B)), useMaterial3: true),
      darkTheme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF00796B), brightness: Brightness.dark),
        useMaterial3: true,
      ),
      routerConfig: ref.watch(routerProvider),
    );
  }
}
