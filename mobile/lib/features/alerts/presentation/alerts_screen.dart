import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../localization/app_localizations.dart';
import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class AlertsScreen extends ConsumerStatefulWidget {
  const AlertsScreen({super.key});

  @override
  ConsumerState<AlertsScreen> createState() => _AlertsScreenState();
}

class _AlertsScreenState extends ConsumerState<AlertsScreen> {
  List<dynamic> _alerts = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final lang = ref.read(languageProvider);
      final res = await ref.read(apiClientProvider).dio.get('/alerts', queryParameters: {'lang': lang});
      if (mounted) setState(() { _alerts = List<dynamic>.from(res.data); _loading = false; });
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _ack(String alertId, String status) async {
    try {
      await ref.read(apiClientProvider).dio.post('/alerts/$alertId/acknowledge', data: {'status': status});
      await _load();
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: _alerts.map((a) {
          final acked = a['acknowledged'] == true;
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
                      Expanded(child: Text(a['title'] ?? '', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15))),
                      RiskBadge(level: a['risk_level']),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(a['message'] ?? ''),
                  const SizedBox(height: 6),
                  Text('Action: ${a['instructions'] ?? ''}', style: const TextStyle(fontWeight: FontWeight.w700)),
                  const SizedBox(height: 6),
                  Text('Authority: ${a['issuing_authority'] ?? ''}', style: const TextStyle(fontSize: 12, color: Colors.grey)),
                  Text('Channels: ${(a['channels'] as List? ?? []).join(', ')}', style: const TextStyle(fontSize: 12, color: Colors.grey)),
                  const SizedBox(height: 8),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      ProvenanceChip(isSimulated: a['is_simulated'] == true),
                      acked
                          ? const Chip(label: Text('Acknowledged ✓'), backgroundColor: Color(0xFFDCFCE7))
                          : TextButton.icon(
                              onPressed: () => _ack(a['id'], 'safe'),
                              icon: const Icon(Icons.check_circle, color: EarlyGuardColors.teal),
                              label: const Text('Acknowledge / I\'m Safe'),
                            ),
                    ],
                  ),
                ],
              ),
            ),
          );
        }).toList(),
      ),
    );
  }
}
