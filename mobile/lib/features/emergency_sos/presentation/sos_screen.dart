import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../../../config/app_config.dart';
import '../../../core/theme/app_theme.dart';
import '../../../localization/app_localizations.dart';
import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class SosScreen extends ConsumerStatefulWidget {
  const SosScreen({super.key});

  @override
  ConsumerState<SosScreen> createState() => _SosScreenState();
}

class _SosScreenState extends ConsumerState<SosScreen> {
  String _category = 'sos_medical';
  String _severity = 'critical';
  final _latCtrl = TextEditingController(text: AppConfig.defaultLat.toString());
  final _lngCtrl = TextEditingController(text: AppConfig.defaultLng.toString());
  final _descCtrl = TextEditingController();
  bool _notifyContacts = true;
  bool _submitting = false;
  List<dynamic> _history = [];
  String? _feedback;

  @override
  void initState() {
    super.initState();
    _loadHistory();
  }

  Future<void> _loadHistory() async {
    try {
      final res = await ref.read(apiClientProvider).dio.get('/incidents/sos');
      if (mounted) setState(() => _history = List<dynamic>.from(res.data));
    } catch (_) {}
  }

  Future<void> _sendSos() async {
    setState(() { _submitting = true; _feedback = null; });
    final lat = double.tryParse(_latCtrl.text.trim()) ?? AppConfig.defaultLat;
    final lng = double.tryParse(_lngCtrl.text.trim()) ?? AppConfig.defaultLng;
    final mutationId = const Uuid().v4();
    final payload = {
      'incident_type': _category,
      'severity': _severity,
      'lat': lat,
      'lng': lng,
      'description': _descCtrl.text.trim().isEmpty ? 'Emergency assistance requested via EarlyGuard SOS' : _descCtrl.text.trim(),
      'notify_emergency_contacts': _notifyContacts,
      'client_mutation_id': mutationId,
    };

    try {
      final res = await ref.read(apiClientProvider).dio.post('/incidents/sos', data: payload);
      setState(() {
        _feedback = 'SOS ${res.data['incident_code']} submitted! Current status: ${res.data['status']}.';
        _submitting = false;
      });
      await _loadHistory();
    } catch (_) {
      // Offline fallback: queue in local SQLite & be completely honest with the user!
      await ref.read(localDbProvider).enqueueMutation(
        clientMutationId: mutationId,
        mutationType: 'sos_create',
        payload: payload,
      );
      await ref.read(syncProvider.notifier).refreshQueueCount();
      setState(() {
        _feedback = 'OFFLINE: SOS queued locally for sync when connectivity returns. EarlyGuard cannot dispatch remote responders without network — please dial local emergency services or send a cellular SMS directly if signal permits.';
        _submitting = false;
      });
    }
  }

  Future<void> _cancelSos(String id) async {
    try {
      await ref.read(apiClientProvider).dio.post('/incidents/sos/$id/cancel');
      await _loadHistory();
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    final l10n = ref.watch(l10nProvider);
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          color: EarlyGuardColors.riskCritical.withValues(alpha: 0.08),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(l10n.t('quick_sos'), style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w900, color: EarlyGuardColors.riskCritical)),
                const SizedBox(height: 6),
                Text(l10n.t('sos_disclaimer'), style: const TextStyle(fontSize: 12)),
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  value: _category,
                  decoration: const InputDecoration(labelText: 'Emergency Category'),
                  items: const [
                    DropdownMenuItem(value: 'sos_medical', child: Text('Medical Emergency')),
                    DropdownMenuItem(value: 'sos_flood', child: Text('Flood / Trapped by Water')),
                    DropdownMenuItem(value: 'sos_landslide', child: Text('Landslide / Buried Structure')),
                    DropdownMenuItem(value: 'sos_road_crash', child: Text('Road / Boda-Boda Accident')),
                    DropdownMenuItem(value: 'sos_security', child: Text('Safety / Police Assistance')),
                  ],
                  onChanged: (v) => setState(() => _category = v ?? 'sos_medical'),
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(child: TextField(controller: _latCtrl, decoration: const InputDecoration(labelText: 'GPS Latitude'))),
                    const SizedBox(width: 8),
                    Expanded(child: TextField(controller: _lngCtrl, decoration: const InputDecoration(labelText: 'GPS Longitude'))),
                  ],
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _descCtrl,
                  maxLines: 2,
                  decoration: const InputDecoration(labelText: 'Optional Description (injuries, landmarks)'),
                ),
                SwitchListTile(
                  value: _notifyContacts,
                  onChanged: (v) => setState(() => _notifyContacts = v),
                  title: const Text('Notify my Emergency Contacts'),
                  contentPadding: EdgeInsets.zero,
                ),
                const SizedBox(height: 10),
                ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: EarlyGuardColors.riskCritical,
                    foregroundColor: Colors.white,
                    minimumSize: const Size(double.infinity, 60),
                  ),
                  onPressed: _submitting ? null : _sendSos,
                  icon: const Icon(Icons.sos, size: 28),
                  label: Text(_submitting ? 'Submitting…' : l10n.t('send_sos_now')),
                ),
                if (_feedback != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 12),
                    child: Text(_feedback!, style: const TextStyle(fontWeight: FontWeight.w700)),
                  ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        const Text('Emergency SOS Status & History', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
        const SizedBox(height: 6),
        ..._history.map((item) => Card(
              child: ListTile(
                title: Text('${item['incident_code']} · ${item['incident_type']}', style: const TextStyle(fontWeight: FontWeight.w700)),
                subtitle: Text('Status: ${item['status'].toString().toUpperCase()}\n${item['location_label'] ?? ''}'),
                isThreeLine: true,
                trailing: (item['status'] != 'resolved' && item['status'] != 'cancelled')
                    ? TextButton(onPressed: () => _cancelSos(item['id']), child: const Text('Cancel'))
                    : RiskBadge(level: item['severity']),
              ),
            )),
      ],
    );
  }
}
