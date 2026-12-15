import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class ResponderDashboardScreen extends ConsumerStatefulWidget {
  const ResponderDashboardScreen({super.key});

  @override
  ConsumerState<ResponderDashboardScreen> createState() => _ResponderDashboardScreenState();
}

class _ResponderDashboardScreenState extends ConsumerState<ResponderDashboardScreen> {
  List<dynamic> _assignments = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final res = await ref.read(apiClientProvider).dio.get('/responders/assignments');
      if (mounted) setState(() { _assignments = List<dynamic>.from(res.data); _loading = false; });
    } catch (e) {
      if (mounted) setState(() { _error = e.toString(); _loading = false; });
    }
  }

  Future<void> _updateStatus(String id, String status) async {
    try {
      await ref.read(apiClientProvider).dio.patch('/responders/assignments/$id/status', data: {'status': status});
      await _load();
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Responder Dispatch Console')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Padding(padding: const EdgeInsets.all(20), child: Text('Access restricted or error:\n$_error')))
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(
                    padding: const EdgeInsets.all(16),
                    children: _assignments.isEmpty
                        ? [const Card(child: ListTile(title: Text('No active incident assignments right now.')))]
                        : _assignments.map((a) {
                            final inc = (a['incident'] as Map<String, dynamic>?) ?? {};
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
                                        Text(inc['incident_code'] ?? 'Incident', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                                        RiskBadge(level: inc['severity']),
                                      ],
                                    ),
                                    const SizedBox(height: 6),
                                    Text('Status: ${a['status'].toString().toUpperCase()} · ETA: ${a['eta_minutes'] ?? '?'} min'),
                                    Text('Location: ${inc['location_label'] ?? ''} (${inc['lat']}, ${inc['lng']})'),
                                    if (inc['victim_name'] != null)
                                      Text('Victim: ${inc['victim_name']} · Phone: ${inc['victim_phone'] ?? 'N/A'}', style: const TextStyle(fontWeight: FontWeight.w600)),
                                    if (inc['description'] != null) Text(inc['description']),
                                    const SizedBox(height: 10),
                                    Wrap(
                                      spacing: 8,
                                      runSpacing: 6,
                                      children: [
                                        OutlinedButton(onPressed: () => _updateStatus(a['id'], 'acknowledged'), child: const Text('Accept')),
                                        OutlinedButton(onPressed: () => _updateStatus(a['id'], 'en_route'), child: const Text('En Route')),
                                        OutlinedButton(onPressed: () => _updateStatus(a['id'], 'on_scene'), child: const Text('On Scene')),
                                        ElevatedButton(
                                          style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.teal, foregroundColor: Colors.white),
                                          onPressed: () => _updateStatus(a['id'], 'resolved'),
                                          child: const Text('Resolve'),
                                        ),
                                      ],
                                    ),
                                  ],
                                ),
                              ),
                            );
                          }).toList(),
                  ),
                ),
    );
  }
}

class DistrictAuthorityScreen extends ConsumerStatefulWidget {
  const DistrictAuthorityScreen({super.key});

  @override
  ConsumerState<DistrictAuthorityScreen> createState() => _DistrictAuthorityScreenState();
}

class _DistrictAuthorityScreenState extends ConsumerState<DistrictAuthorityScreen> {
  Map<String, dynamic>? _analytics;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final res = await ref.read(apiClientProvider).dio.get('/admin/analytics');
      if (mounted) setState(() { _analytics = Map<String, dynamic>.from(res.data); _loading = false; });
    } catch (e) {
      if (mounted) setState(() { _error = e.toString(); _loading = false; });
    }
  }

  @override
  Widget build(BuildContext context) {
    final summary = (_analytics?['summary'] as Map<String, dynamic>?) ?? {};
    final huawei = (_analytics?['huawei_integrations'] as List?) ?? [];
    return Scaffold(
      appBar: AppBar(title: const Text('District Authority & Operations')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Padding(padding: const EdgeInsets.all(20), child: Text('Authority role required:\n$_error')))
              : ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text('Regional Summary', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
                            const SizedBox(height: 8),
                            ...summary.entries.map((e) => Padding(
                                  padding: const EdgeInsets.symmetric(vertical: 3),
                                  child: Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Text(e.key.replaceAll('_', ' ')),
                                      Text('${e.value}', style: const TextStyle(fontWeight: FontWeight.w800)),
                                    ],
                                  ),
                                )),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    const Text('Huawei Ecosystem Adapters (Honest Status)', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
                    const SizedBox(height: 6),
                    ...huawei.map((h) => Card(
                          child: ListTile(
                            title: Text(h['service'] ?? ''),
                            subtitle: Text('Mode: ${h['mode']} · Connected: ${h['connected']}'),
                          ),
                        )),
                  ],
                ),
    );
  }
}

class DemoControlScreen extends ConsumerStatefulWidget {
  const DemoControlScreen({super.key});

  @override
  ConsumerState<DemoControlScreen> createState() => _DemoControlScreenState();
}

class _DemoControlScreenState extends ConsumerState<DemoControlScreen> {
  String _output = 'Tap any scenario to run a live DETECT → PREDICT → WARN → RESPOND simulation.';
  bool _busy = false;

  static const _scenarios = [
    ('rising_river', '1. Rising River (DETECT)'),
    ('flood_escalation', '2. Flood Escalation (PREDICT)'),
    ('community_warning', '3. Community Warning (WARN)'),
    ('evacuation_response', '4. Evacuation Response'),
    ('motorcycle_crash', '5. Boda-Boda Crash Event'),
    ('sos_request', '6. SOS Request Escalation'),
    ('responder_assignment', '7. Responder Assignment'),
    ('incident_resolution', '8. Incident Resolution'),
    ('full_workflow', '▶ Run Full 8-Step Workflow'),
  ];

  Future<void> _run(String key) async {
    setState(() { _busy = true; _output = 'Executing $key…'; });
    try {
      final res = await ref.read(apiClientProvider).dio.post('/demo/simulate/$key');
      setState(() {
        _output = const JsonEncoder.withIndent('  ').convert(res.data);
        _busy = false;
      });
    } catch (e) {
      setState(() { _output = 'Error: $e'; _busy = false; });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Emergency Scenario Simulator')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text(
            'All data generated below is explicitly flagged as simulated (is_simulated=true).',
            style: TextStyle(fontWeight: FontWeight.w600, color: Colors.deepPurple),
          ),
          const SizedBox(height: 12),
          ..._scenarios.map((s) => Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: s.$1 == 'full_workflow' ? EarlyGuardColors.teal : EarlyGuardColors.navy,
                    foregroundColor: Colors.white,
                  ),
                  onPressed: _busy ? null : () => _run(s.$1),
                  child: Text(s.$2),
                ),
              )),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: SelectableText(_output, style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
            ),
          ),
        ],
      ),
    );
  }
}
