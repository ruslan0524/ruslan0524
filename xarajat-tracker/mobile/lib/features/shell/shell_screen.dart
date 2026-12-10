import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../history/history_screen.dart';
import '../home/home_screen.dart';
import '../stats/stats_screen.dart';

/// Pastki navigatsiya (Asosiy / Tarix / Statistika) va tezkor «+ Qo'shish» tugmasi.
class ShellScreen extends StatefulWidget {
  const ShellScreen({super.key});

  @override
  State<ShellScreen> createState() => _ShellScreenState();
}

class _ShellScreenState extends State<ShellScreen> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(
        index: _index,
        children: [
          HomeScreen(onSeeAll: () => setState(() => _index = 1)),
          const HistoryScreen(),
          const StatsScreen(),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        key: const Key('addButton'),
        onPressed: () => context.push('/tx/new'),
        icon: const Icon(Icons.add),
        label: const Text('Qo\'shish'),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Asosiy'),
          NavigationDestination(icon: Icon(Icons.list_alt_outlined), selectedIcon: Icon(Icons.list_alt), label: 'Tarix'),
          NavigationDestination(
              icon: Icon(Icons.pie_chart_outline), selectedIcon: Icon(Icons.pie_chart), label: 'Statistika'),
        ],
      ),
    );
  }
}
