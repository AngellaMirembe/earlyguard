import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../features/alerts/presentation/alerts_screen.dart';
import '../features/authentication/presentation/auth_screens.dart';
import '../features/dashboard/presentation/dashboard_screen.dart';
import '../features/emergency_sos/presentation/sos_screen.dart';
import '../features/facilities/presentation/facilities_screen.dart';
import '../features/flood/presentation/flood_screen.dart';
import '../features/hazard_map/presentation/hazard_map_screen.dart';
import '../features/incident_reporting/presentation/incident_report_screen.dart';
import '../features/landslide/presentation/landslide_screen.dart';
import '../features/onboarding/presentation/onboarding_screen.dart';
import '../features/profile/presentation/profile_settings_screen.dart';
import '../features/responder/presentation/responder_district_screens.dart';
import '../features/road_safety/presentation/road_safety_screen.dart';
import '../localization/app_localizations.dart';
import '../shared/providers/app_providers.dart';
import '../shared/widgets/earlyguard_widgets.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final auth = ref.watch(authProvider);

  return GoRouter(
    initialLocation: '/onboarding',
    redirect: (context, state) {
      final path = state.uri.path;
      final isPublic = path == '/onboarding' || path == '/login' || path == '/register' || path == '/forgot-password';
      if (!auth.initialized) return null;
      if (!auth.isAuthenticated && !isPublic) return '/login';
      if (auth.isAuthenticated && (path == '/login' || path == '/onboarding')) return '/home';
      return null;
    },
    routes: [
      GoRoute(path: '/onboarding', builder: (_, __) => const OnboardingScreen()),
      GoRoute(path: '/login', builder: (_, __) => const LoginScreen()),
      GoRoute(path: '/register', builder: (_, __) => const RegisterScreen()),
      GoRoute(path: '/forgot-password', builder: (_, __) => const ForgotPasswordScreen()),
      ShellRoute(
        builder: (context, state, child) => _MainAppShell(location: state.uri.path, child: child),
        routes: [
          GoRoute(path: '/home', builder: (_, __) => const DashboardScreen()),
          GoRoute(path: '/map', builder: (_, __) => const HazardMapScreen()),
          GoRoute(path: '/alerts', builder: (_, __) => const AlertsScreen()),
          GoRoute(path: '/sos', builder: (_, __) => const SosScreen()),
          GoRoute(path: '/modules', builder: (_, __) => const ModulesAndProfileScreen()),
        ],
      ),
      GoRoute(path: '/flood', builder: (_, __) => const FloodMonitoringScreen()),
      GoRoute(path: '/landslide', builder: (_, __) => const LandslideMonitoringScreen()),
      GoRoute(path: '/road-safety', builder: (_, __) => const RoadSafetyScreen()),
      GoRoute(path: '/report', builder: (_, __) => const IncidentReportScreen()),
      GoRoute(path: '/facilities', builder: (_, __) => const FacilitiesScreen()),
      GoRoute(path: '/responder', builder: (_, __) => const ResponderDashboardScreen()),
      GoRoute(path: '/district-admin', builder: (_, __) => const DistrictAuthorityScreen()),
      GoRoute(path: '/demo', builder: (_, __) => const DemoControlScreen()),
    ],
  );
});

class _MainAppShell extends ConsumerWidget {
  final String location;
  final Widget child;
  const _MainAppShell({required this.location, required this.child});

  static const _tabs = ['/home', '/map', '/alerts', '/sos', '/modules'];

  int _currentIndex() {
    final idx = _tabs.indexWhere((t) => location.startsWith(t));
    return idx >= 0 ? idx : 0;
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = ref.watch(l10nProvider);
    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            const Icon(Icons.shield, size: 22),
            const SizedBox(width: 8),
            Text(l10n.t('app_name'), style: const TextStyle(fontWeight: FontWeight.w800)),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Sync Now',
            icon: const Icon(Icons.sync),
            onPressed: () => ref.read(syncProvider.notifier).syncNow(),
          ),
        ],
      ),
      body: Column(
        children: [
          const StatusBanners(),
          Expanded(child: child),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _currentIndex(),
        onDestinationSelected: (i) => context.go(_tabs[i]),
        destinations: [
          NavigationDestination(icon: const Icon(Icons.home_outlined), selectedIcon: const Icon(Icons.home), label: l10n.t('nav_home')),
          NavigationDestination(icon: const Icon(Icons.map_outlined), selectedIcon: const Icon(Icons.map), label: l10n.t('nav_map')),
          NavigationDestination(icon: const Icon(Icons.notifications_outlined), selectedIcon: const Icon(Icons.notifications), label: l10n.t('nav_alerts')),
          NavigationDestination(icon: const Icon(Icons.sos, color: Colors.red), label: l10n.t('nav_sos')),
          NavigationDestination(icon: const Icon(Icons.person_outline), selectedIcon: const Icon(Icons.person), label: 'Profile'),
        ],
      ),
    );
  }
}
