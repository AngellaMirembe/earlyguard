import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class LandslideMonitoringScreen extends ConsumerStatefulWidget {
  const LandslideMonitoringScreen({super.key});

  @override
  ConsumerState<LandslideMonitoringScreen> createState() => _LandslideMonitoringScreenState();
}

class _LandslideMonitoringScreenState extends ConsumerState<LandslideMonitoringScreen> {
  List<dynamic> _stations = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final res = await ref.read(apiClientProvider).dio.get('/landslides/stations');
      if (mounted) setState(() { _stations = List<dynamic>.from(res.data); _loading = false; });
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Landslide & Slope Monitoring')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  ..._stations.map((s) {
                    final m = (s['latest_metrics'] as Map<String, dynamic>?) ?? {};
                    final risk = (s['risk_assessment'] as Map<String, dynamic>?) ?? {};
                    final factors = List<String>.from(risk['contributing_factors'] ?? const []);
                    return Card(
                      margin: const EdgeInsets.only(bottom: 12),
                      child: Padding(
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Expanded(child: Text(s['name'] ?? '', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15))),
                                RiskBadge(level: risk['risk_level'] ?? 'unknown'),
                              ],
                            ),
                            const SizedBox(height: 8),
                            Wrap(
                              spacing: 12,
                              runSpacing: 6,
                              children: [
                                Text('Soil Moisture: ${m['soil_moisture']?['value'] ?? 'N/A'}%'),
                                Text('Ground Tilt: ${m['ground_tilt']?['value'] ?? 'N/A'}°'),
                                Text('Rainfall: ${m['rainfall']?['value'] ?? 'N/A'} mm/h'),
                              ],
                            ),
                            const Divider(height: 18),
                            const Text('Why this risk level was assigned:', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                            const SizedBox(height: 4),
                            ...factors.map((f) => Text('• $f', style: const TextStyle(fontSize: 13))),
                            const SizedBox(height: 8),
                            ProvenanceChip(isSimulated: s['is_simulated'] == true, freshness: s['data_freshness_status']),
                          ],
                        ),
                      ),
                    );
                  }),
                  const Card(
                    child: Padding(
                      padding: EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Landslide Warning Signs & Evacuation Guidance', style: TextStyle(fontWeight: FontWeight.w800)),
                          SizedBox(height: 6),
                          Text('• Evacuate immediately if you observe new ground cracks, bulging soil, tilting trees/poles, or sudden muddy spring water.\n• Move laterally away from the landslide path — never shelter directly below a saturated ridge.'),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
    );
  }
}
