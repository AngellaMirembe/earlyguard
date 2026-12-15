import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../localization/app_localizations.dart';
import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class DashboardScreen extends ConsumerStatefulWidget {
  const DashboardScreen({super.key});

  @override
  ConsumerState<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends ConsumerState<DashboardScreen> {
  Map<String, dynamic>? _data;
  bool _loading = true;
  bool _fromCache = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    final api = ref.read(apiClientProvider);
    final localDb = ref.read(localDbProvider);
    final lang = ref.read(languageProvider);
    try {
      final res = await api.dio.get('/hazards/dashboard', queryParameters: {'lang': lang});
      final map = Map<String, dynamic>.from(res.data);
      await localDb.putCache('dashboard', map);
      if (mounted) setState(() { _data = map; _fromCache = false; _loading = false; });
    } catch (_) {
      final cached = await localDb.getCache('dashboard');
      if (mounted) {
        setState(() {
          _data = cached != null ? Map<String, dynamic>.from(cached['data']) : null;
          _fromCache = true;
          _loading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = ref.watch(l10nProvider);
    final user = ref.watch(authProvider).user;

    if (_loading) return const Center(child: CircularProgressIndicator());
    final overall = (_data?['overall_risk'] as Map<String, dynamic>?) ?? {};
    final hazards = (_data?['hazards'] as Map<String, dynamic>?) ?? {};
    final flood = (hazards['flood'] as Map<String, dynamic>?) ?? {};
    final landslide = (hazards['landslide'] as Map<String, dynamic>?) ?? {};
    final road = (hazards['road_safety'] as Map<String, dynamic>?) ?? {};
    final alerts = (_data?['active_alerts'] as List?) ?? [];
    final facilities = (_data?['nearby_facilities'] as List?) ?? [];
    final location = (_data?['location'] as Map<String, dynamic>?) ?? {};

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Greeting & Role
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Hello, ${user?.fullName ?? 'EarlyGuard User'}', style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800)),
                    Text('${location['district_name'] ?? 'Rwenzori Region'} · ${user?.roleDisplay ?? ''}', style: const TextStyle(color: Colors.grey)),
                  ],
                ),
              ),
              if (_fromCache) const Chip(label: Text('CACHED', style: TextStyle(fontSize: 11))),
            ],
          ),
          const SizedBox(height: 12),

          // Overall Risk Hero Card
          Card(
            color: EarlyGuardColors.navy,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(l10n.t('overall_risk'), style: const TextStyle(color: Colors.white70, fontWeight: FontWeight.w600)),
                      RiskBadge(level: overall['risk_level'], large: true),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    overall['risk_level'] == 'unknown'
                        ? l10n.t('unknown_safety_note')
                        : (overall['safety_note'] ?? 'Monitor local updates closely.'),
                    style: const TextStyle(color: Colors.white, fontSize: 13),
                  ),
                  const SizedBox(height: 8),
                  ProvenanceChip(isSimulated: overall['is_simulated'] == true, freshness: flood['data_freshness_status']),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Quick Emergency Actions
          Row(
            children: [
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.riskCritical, foregroundColor: Colors.white),
                  onPressed: () => context.go('/sos'),
                  icon: const Icon(Icons.sos),
                  label: Text(l10n.t('quick_sos')),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.teal, foregroundColor: Colors.white),
                  onPressed: () => context.push('/report'),
                  icon: const Icon(Icons.report_problem),
                  label: Text(l10n.t('report_incident')),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // 3 Hazard Summary Cards
          _HazardMiniCard(
            title: l10n.t('flood_risk'),
            icon: Icons.water,
            riskLevel: flood['risk_level'] ?? 'unknown',
            subtitle: '${flood['location_name'] ?? 'Unavailable'} · Peak: ${flood['predicted_peak_value'] ?? 'N/A'} ${flood['predicted_peak_unit'] ?? ''}',
            source: flood['data_source'] ?? 'unavailable',
            onTap: () => context.push('/flood'),
          ),
          _HazardMiniCard(
            title: l10n.t('landslide_risk'),
            icon: Icons.landscape,
            riskLevel: landslide['risk_level'] ?? 'unknown',
            subtitle: landslide['location_name'] ?? 'Unavailable',
            source: landslide['data_source'] ?? 'unavailable',
            onTap: () => context.push('/landslide'),
          ),
          _HazardMiniCard(
            title: l10n.t('road_safety'),
            icon: Icons.two_wheeler,
            riskLevel: road['risk_level'] ?? 'unknown',
            subtitle: 'Monitored corridor black spots: ${road['monitored_black_spots'] ?? 0}',
            source: road['data_source'] ?? 'unavailable',
            onTap: () => context.push('/road-safety'),
          ),
          const SizedBox(height: 14),

          // Active Warnings
          Text(l10n.t('active_alerts'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800)),
          const SizedBox(height: 6),
          if (alerts.isEmpty)
            const Card(child: ListTile(title: Text('No active emergency alerts for your district.')))
          else
            ...alerts.take(3).map((a) => Card(
                  child: ListTile(
                    leading: Icon(Icons.warning_amber_rounded, color: EarlyGuardColors.forRisk(a['risk_level'])),
                    title: Text(a['title'] ?? '', style: const TextStyle(fontWeight: FontWeight.w700)),
                    subtitle: Text(a['message'] ?? '', maxLines: 2, overflow: TextOverflow.ellipsis),
                    trailing: RiskBadge(level: a['risk_level']),
                    onTap: () => context.go('/alerts'),
                  ),
                )),
          const SizedBox(height: 14),

          // Nearby Emergency Facilities
          Text(l10n.t('nearby_facilities'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800)),
          const SizedBox(height: 6),
          ...facilities.take(3).map((f) => Card(
                child: ListTile(
                  leading: const Icon(Icons.local_hospital, color: EarlyGuardColors.teal),
                  title: Text(f['name'] ?? ''),
                  subtitle: Text('${f['facility_type']} · ${f['distance_km']} km away · Status: ${f['availability_status']}'),
                  onTap: () => context.push('/facilities'),
                ),
              )),
        ],
      ),
    );
  }
}

class _HazardMiniCard extends StatelessWidget {
  final String title;
  final IconData icon;
  final String riskLevel;
  final String subtitle;
  final String source;
  final VoidCallback onTap;

  const _HazardMiniCard({
    required this.title,
    required this.icon,
    required this.riskLevel,
    required this.subtitle,
    required this.source,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: EarlyGuardColors.forRisk(riskLevel).withValues(alpha: 0.15),
          child: Icon(icon, color: EarlyGuardColors.forRisk(riskLevel)),
        ),
        title: Row(
          children: [
            Expanded(child: Text(title, style: const TextStyle(fontWeight: FontWeight.w700))),
            RiskBadge(level: riskLevel),
          ],
        ),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const SizedBox(height: 4),
            Text(subtitle),
            Text('Source: $source', style: const TextStyle(fontSize: 11, color: Colors.grey)),
          ],
        ),
        onTap: onTap,
      ),
    );
  }
}
