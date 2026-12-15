import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../localization/app_localizations.dart';
import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class RoadSafetyScreen extends ConsumerStatefulWidget {
  const RoadSafetyScreen({super.key});

  @override
  ConsumerState<RoadSafetyScreen> createState() => _RoadSafetyScreenState();
}

class _RoadSafetyScreenState extends ConsumerState<RoadSafetyScreen> {
  List<dynamic> _blackSpots = [];
  List<dynamic> _events = [];
  String? _activeCrashEventId;
  int _countdown = 0;
  Timer? _timer;
  String? _statusMessage;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final api = ref.read(apiClientProvider).dio;
      final bs = await api.get('/crashes/black-spots');
      final ev = await api.get('/crashes/events');
      if (mounted) {
        setState(() {
          _blackSpots = List<dynamic>.from(bs.data);
          _events = List<dynamic>.from(ev.data);
        });
      }
    } catch (_) {}
  }

  Future<void> _triggerSimulatedCrash() async {
    try {
      final res = await ref.read(apiClientProvider).dio.post('/crashes/events/suspect', data: {
        'source_type': 'simulated_crash',
        'lat': 0.3910,
        'lng': 30.2050,
        'peak_g_force': 6.4,
        'tilt_angle_deg': 76.0,
        'speed_drop_kmh': 40.0,
        'cancel_window_seconds': 30,
        'is_simulated': true,
      });
      final ev = res.data['event'];
      if (ev != null) {
        _timer?.cancel();
        setState(() {
          _activeCrashEventId = ev['id'];
          _countdown = (ev['cancel_window_seconds'] as num?)?.toInt() ?? 30;
          _statusMessage = 'Simulated crash event received. Tap "I AM SAFE" within $_countdown seconds to cancel.';
        });
        _timer = Timer.periodic(const Duration(seconds: 1), (t) {
          if (!mounted) { t.cancel(); return; }
          if (_countdown <= 1) {
            t.cancel();
            _confirmCrashEscalation();
          } else {
            setState(() => _countdown--);
          }
        });
      }
    } catch (e) {
      setState(() => _statusMessage = 'Error: $e');
    }
  }

  Future<void> _cancelCrash() async {
    _timer?.cancel();
    final id = _activeCrashEventId;
    if (id == null) return;
    try {
      await ref.read(apiClientProvider).dio.post('/crashes/events/$id/cancel');
      setState(() {
        _activeCrashEventId = null;
        _countdown = 0;
        _statusMessage = 'False alarm cancelled — you confirmed you are safe. No responders were dispatched.';
      });
      await _load();
    } catch (e) {
      setState(() => _statusMessage = 'Cancel error: $e');
    }
  }

  Future<void> _confirmCrashEscalation() async {
    _timer?.cancel();
    final id = _activeCrashEventId;
    if (id == null) return;
    try {
      final res = await ref.read(apiClientProvider).dio.post('/crashes/events/$id/confirm');
      setState(() {
        _activeCrashEventId = null;
        _countdown = 0;
        _statusMessage = 'ESCALATED! Incident ${res.data['incident_code']} submitted (Status: ${res.data['incident_status']}). Responder: ${res.data['assigned_responder'] ?? 'Pending'}.';
      });
      await _load();
    } catch (e) {
      setState(() => _statusMessage = 'Escalation error: $e');
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final user = ref.watch(authProvider).user;
    final l10n = ref.watch(l10nProvider);
    final moto = user?.motorcycle;

    return Scaffold(
      appBar: AppBar(title: const Text('Road Safety & Boda-Boda Crash Detection')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Active 30s Cancellation Countdown Banner
          if (_activeCrashEventId != null)
            Card(
              color: EarlyGuardColors.riskCritical,
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  children: [
                    Text(l10n.t('crash_cancel_title'), style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w900)),
                    const SizedBox(height: 8),
                    Text('Escalating to Responders in $_countdown s', style: const TextStyle(color: Colors.amberAccent, fontSize: 26, fontWeight: FontWeight.w900)),
                    const SizedBox(height: 12),
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton(
                        style: ElevatedButton.styleFrom(backgroundColor: Colors.white, foregroundColor: EarlyGuardColors.riskCritical),
                        onPressed: _cancelCrash,
                        child: Text(l10n.t('im_safe_cancel')),
                      ),
                    ),
                    const SizedBox(height: 8),
                    TextButton(
                      onPressed: _confirmCrashEscalation,
                      child: const Text('Escalate Immediately', style: TextStyle(color: Colors.white)),
                    ),
                  ],
                ),
              ),
            ),

          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Crash-Detection Hardware Status', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                  const SizedBox(height: 6),
                  Text('Motorcycle: ${moto?['plate_number'] ?? 'Not registered'} (${moto?['make_model'] ?? '—'})'),
                  Text('Device Status: ${moto?['crash_device_status'] ?? 'not_paired'} · Cancel Window: ${moto?['cancel_window_seconds'] ?? 30}s'),
                  const SizedBox(height: 6),
                  const Text(
                    'Honesty Notice: Ordinary smartphones alone cannot reliably detect every motorcycle accident. Hardware-mounted IMU crash devices provide primary Stage-1 sensing; below is a clearly labelled Simulated Crash mode for prototype evaluation.',
                    style: TextStyle(fontSize: 12, color: Colors.grey),
                  ),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton.icon(
                      style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.riskHigh, foregroundColor: Colors.white),
                      onPressed: _activeCrashEventId == null ? _triggerSimulatedCrash : null,
                      icon: const Icon(Icons.warning_amber_rounded),
                      label: const Text('Simulate Motorcycle Crash (30s Cancel Test)'),
                    ),
                  ),
                  if (_statusMessage != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 10),
                      child: Text(_statusMessage!, style: const TextStyle(fontWeight: FontWeight.w600)),
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          const Text('Fort Portal – Kasese & Rwenzori Black Spots', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
          const SizedBox(height: 6),
          ..._blackSpots.map((b) => Card(
                child: ListTile(
                  leading: Icon(Icons.dangerous, color: EarlyGuardColors.forRisk(b['risk_level'])),
                  title: Text(b['name'] ?? '', style: const TextStyle(fontWeight: FontWeight.w700)),
                  subtitle: Text('${b['corridor']} · Factors: ${(b['hazard_factors'] as List? ?? []).join(', ')}'),
                  trailing: RiskBadge(level: b['risk_level']),
                ),
              )),
          const SizedBox(height: 14),
          const Text('Crash Event History', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
          ..._events.map((e) => Card(
                child: ListTile(
                  title: Text('${e['source_type']} · ${e['peak_g_force']}G / ${e['tilt_angle_deg']}°'),
                  subtitle: Text('Status: ${e['status']} · Severity: ${e['estimated_severity']}'),
                  trailing: RiskBadge(level: e['estimated_severity']),
                ),
              )),
        ],
      ),
    );
  }
}
