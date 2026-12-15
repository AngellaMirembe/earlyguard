import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class FloodMonitoringScreen extends ConsumerStatefulWidget {
  const FloodMonitoringScreen({super.key});

  @override
  ConsumerState<FloodMonitoringScreen> createState() => _FloodMonitoringScreenState();
}

class _FloodMonitoringScreenState extends ConsumerState<FloodMonitoringScreen> {
  List<dynamic> _stations = [];
  List<dynamic> _predictions = [];
  List<FlSpot> _trendSpots = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final api = ref.read(apiClientProvider).dio;
      final resStn = await api.get('/floods/stations');
      final resPred = await api.get('/floods/predictions');
      final stns = List<dynamic>.from(resStn.data);
      final spots = <FlSpot>[];
      if (stns.isNotEmpty) {
        final readRes = await api.get('/floods/stations/${stns.first['id']}/readings');
        final readings = List<dynamic>.from(readRes.data['readings'] ?? [])
            .where((r) => r['metric'] == 'river_level')
            .toList();
        for (int i = 0; i < readings.length; i++) {
          spots.add(FlSpot(i.toDouble(), (readings[i]['value'] as num).toDouble()));
        }
      }
      if (mounted) {
        setState(() {
          _stations = stns;
          _predictions = List<dynamic>.from(resPred.data);
          _trendSpots = spots;
          _loading = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Flood Monitoring (River Nyamwamba)')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  if (_trendSpots.isNotEmpty)
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text('River Nyamwamba Water Level Trend (m)', style: TextStyle(fontWeight: FontWeight.w800)),
                            const SizedBox(height: 6),
                            const ProvenanceChip(isSimulated: true, freshness: 'fresh'),
                            const SizedBox(height: 16),
                            SizedBox(
                              height: 180,
                              child: LineChart(
                                LineChartData(
                                  gridData: const FlGridData(show: true),
                                  titlesData: const FlTitlesData(show: true),
                                  borderData: FlBorderData(show: true),
                                  lineBarsData: [
                                    LineChartBarData(
                                      spots: _trendSpots,
                                      isCurved: true,
                                      color: EarlyGuardColors.teal,
                                      barWidth: 3,
                                      belowBarData: BarAreaData(show: true, color: EarlyGuardColors.teal.withValues(alpha: 0.15)),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  const SizedBox(height: 12),
                  const Text('1–6 Hour Flood Forecasts', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
                  const SizedBox(height: 6),
                  ..._predictions.map((p) => Card(
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Expanded(child: Text(p['location_name'] ?? '', style: const TextStyle(fontWeight: FontWeight.w700))),
                                  RiskBadge(level: p['risk_level']),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Text('Predicted Peak: ${p['predicted_peak_value']} ${p['predicted_peak_unit']} · Horizon: ${p['forecast_horizon_hours']}h'),
                              if (p['confidence_interval'] != null)
                                Text('Confidence Range: ${p['confidence_interval']} · Model: ${p['model_type']}'),
                              if (p['threshold_crossing_eta_minutes'] != null)
                                Text('Threshold ETA: ~${p['threshold_crossing_eta_minutes']} min', style: const TextStyle(fontWeight: FontWeight.w700, color: EarlyGuardColors.riskHigh)),
                              const SizedBox(height: 6),
                              ProvenanceChip(isSimulated: p['is_simulated'] == true, freshness: p['data_freshness_status']),
                            ],
                          ),
                        ),
                      )),
                  const SizedBox(height: 12),
                  const Text('Monitoring Stations', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
                  ..._stations.map((s) {
                    final m = (s['latest_metrics'] as Map<String, dynamic>?) ?? {};
                    return Card(
                      child: ListTile(
                        leading: const Icon(Icons.water_drop, color: EarlyGuardColors.teal),
                        title: Text(s['name'] ?? ''),
                        subtitle: Text(
                          'River: ${m['river_level']?['value'] ?? 'N/A'} m · Rain: ${m['rainfall']?['value'] ?? 'N/A'} mm/h · Freshness: ${s['data_freshness_status']}',
                        ),
                      ),
                    );
                  }),
                  const SizedBox(height: 12),
                  const Card(
                    child: Padding(
                      padding: EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Flood Preparedness Instructions', style: TextStyle(fontWeight: FontWeight.w800)),
                          SizedBox(height: 6),
                          Text('• Move to higher ground immediately when River Nyamwamba crosses High/Critical thresholds.\n• Never cross flooded bridges or fast-moving muddy water on foot or boda-boda.\n• Keep identity documents, medicines, flashlight, and charged phone in a waterproof bag.'),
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
