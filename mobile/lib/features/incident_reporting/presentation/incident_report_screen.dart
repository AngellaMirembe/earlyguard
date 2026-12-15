import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../../../config/app_config.dart';
import '../../../core/theme/app_theme.dart';
import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class IncidentReportScreen extends ConsumerStatefulWidget {
  const IncidentReportScreen({super.key});

  @override
  ConsumerState<IncidentReportScreen> createState() => _IncidentReportScreenState();
}

class _IncidentReportScreenState extends ConsumerState<IncidentReportScreen> {
  String _category = 'flooding';
  String _severity = 'moderate';
  final _titleCtrl = TextEditingController();
  final _descCtrl = TextEditingController();
  final _locCtrl = TextEditingController(text: 'Kasese / Rwenzori');
  final _latCtrl = TextEditingController(text: AppConfig.defaultLat.toString());
  final _lngCtrl = TextEditingController(text: AppConfig.defaultLng.toString());
  List<dynamic> _reports = [];
  String? _statusMsg;

  static const _categories = {
    'flooding': 'Flooding',
    'rising_river': 'Rising River Levels',
    'landslide_signs': 'Landslide Signs / Cracks',
    'road_accident': 'Road Accident',
    'fallen_tree': 'Fallen Tree',
    'blocked_road': 'Blocked Road',
    'damaged_bridge': 'Damaged Bridge',
    'dangerous_infrastructure': 'Dangerous Infrastructure',
    'other': 'Other Emergency',
  };

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final res = await ref.read(apiClientProvider).dio.get('/incidents/reports');
      if (mounted) setState(() => _reports = List<dynamic>.from(res.data));
    } catch (_) {}
  }

  Future<void> _submit() async {
    if (_titleCtrl.text.trim().length < 4 || _descCtrl.text.trim().length < 5) {
      setState(() => _statusMsg = 'Please enter a descriptive title and details.');
      return;
    }
    final mutationId = const Uuid().v4();
    final payload = {
      'category': _category,
      'severity': _severity,
      'title': _titleCtrl.text.trim(),
      'description': _descCtrl.text.trim(),
      'location_label': _locCtrl.text.trim(),
      'lat': double.tryParse(_latCtrl.text.trim()) ?? AppConfig.defaultLat,
      'lng': double.tryParse(_lngCtrl.text.trim()) ?? AppConfig.defaultLng,
      'client_mutation_id': mutationId,
    };

    try {
      final res = await ref.read(apiClientProvider).dio.post('/incidents/reports', data: payload);
      final dup = res.data['possible_duplicate_of'];
      setState(() {
        _statusMsg = dup != null
            ? 'Report submitted (flagged as possible duplicate of nearby report for moderator review).'
            : 'Report submitted successfully! Status: pending verification.';
        _titleCtrl.clear();
        _descCtrl.clear();
      });
      await _load();
    } catch (_) {
      await ref.read(localDbProvider).enqueueMutation(
        clientMutationId: mutationId,
        mutationType: 'incident_report',
        payload: payload,
      );
      await ref.read(syncProvider.notifier).refreshQueueCount();
      setState(() => _statusMsg = 'Saved offline! Your report will automatically sync when internet returns.');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Report Community Incident')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  DropdownButtonFormField<String>(
                    value: _category,
                    decoration: const InputDecoration(labelText: 'Incident Category'),
                    items: _categories.entries.map((e) => DropdownMenuItem(value: e.key, child: Text(e.value))).toList(),
                    onChanged: (v) => setState(() => _category = v ?? 'flooding'),
                  ),
                  const SizedBox(height: 10),
                  DropdownButtonFormField<String>(
                    value: _severity,
                    decoration: const InputDecoration(labelText: 'Estimated Severity'),
                    items: const [
                      DropdownMenuItem(value: 'low', child: Text('LOW')),
                      DropdownMenuItem(value: 'moderate', child: Text('MODERATE')),
                      DropdownMenuItem(value: 'high', child: Text('HIGH')),
                      DropdownMenuItem(value: 'critical', child: Text('CRITICAL')),
                    ],
                    onChanged: (v) => setState(() => _severity = v ?? 'moderate'),
                  ),
                  const SizedBox(height: 10),
                  TextField(controller: _titleCtrl, decoration: const InputDecoration(labelText: 'Short Title')),
                  const SizedBox(height: 10),
                  TextField(controller: _descCtrl, maxLines: 3, decoration: const InputDecoration(labelText: 'What did you observe?')),
                  const SizedBox(height: 10),
                  TextField(controller: _locCtrl, decoration: const InputDecoration(labelText: 'Landmark / Village')),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      Expanded(child: TextField(controller: _latCtrl, decoration: const InputDecoration(labelText: 'Latitude'))),
                      const SizedBox(width: 8),
                      Expanded(child: TextField(controller: _lngCtrl, decoration: const InputDecoration(labelText: 'Longitude'))),
                    ],
                  ),
                  const SizedBox(height: 14),
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.teal, foregroundColor: Colors.white),
                    onPressed: _submit,
                    icon: const Icon(Icons.send),
                    label: const Text('Submit Incident Report (Offline-Ready)'),
                  ),
                  if (_statusMsg != null)
                    Padding(padding: const EdgeInsets.only(top: 10), child: Text(_statusMsg!, style: const TextStyle(fontWeight: FontWeight.w700))),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Text('Recent Community Reports', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
          ..._reports.map((r) => Card(
                child: ListTile(
                  title: Text(r['title'] ?? '', style: const TextStyle(fontWeight: FontWeight.w700)),
                  subtitle: Text('${r['category']} · ${r['location_label'] ?? ''} · Moderation: ${r['moderation_status']}'),
                  trailing: RiskBadge(level: r['severity']),
                ),
              )),
        ],
      ),
    );
  }
}
