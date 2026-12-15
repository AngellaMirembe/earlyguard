import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../config/app_config.dart';
import '../../../core/theme/app_theme.dart';
import '../../../shared/providers/app_providers.dart';
import '../../../shared/widgets/earlyguard_widgets.dart';

class FacilitiesScreen extends ConsumerStatefulWidget {
  const FacilitiesScreen({super.key});

  @override
  ConsumerState<FacilitiesScreen> createState() => _FacilitiesScreenState();
}

class _FacilitiesScreenState extends ConsumerState<FacilitiesScreen> {
  List<dynamic> _items = [];
  String? _filter;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final res = await ref.read(apiClientProvider).dio.get('/facilities', queryParameters: {
        'lat': AppConfig.defaultLat,
        'lng': AppConfig.defaultLng,
        if (_filter != null) 'facility_type': _filter,
      });
      if (mounted) setState(() { _items = List<dynamic>.from(res.data); _loading = false; });
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Emergency Facilities & Evacuation')),
      body: Column(
        children: [
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.all(10),
            child: Row(
              children: [
                (null, 'All'),
                ('hospital', 'Hospitals'),
                ('health_centre', 'Health Centres'),
                ('police', 'Police'),
                ('red_cross', 'Red Cross'),
                ('evacuation_centre', 'Evacuation Centres'),
              ].map((f) => Padding(
                    padding: const EdgeInsets.only(right: 6),
                    child: ChoiceChip(
                      label: Text(f.$2),
                      selected: _filter == f.$1,
                      onSelected: (_) {
                        setState(() => _filter = f.$1);
                        _load();
                      },
                    ),
                  )).toList(),
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : ListView.builder(
                    padding: const EdgeInsets.symmetric(horizontal: 14),
                    itemCount: _items.length,
                    itemBuilder: (_, i) {
                      final f = _items[i];
                      return Card(
                        margin: const EdgeInsets.only(bottom: 10),
                        child: ListTile(
                          leading: Icon(
                            f['facility_type'] == 'evacuation_centre' ? Icons.night_shelter : Icons.local_hospital,
                            color: EarlyGuardColors.teal,
                          ),
                          title: Text(f['name'] ?? '', style: const TextStyle(fontWeight: FontWeight.w700)),
                          subtitle: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('${f['facility_type']} · ${f['distance_km'] ?? '?'} km · Status: ${f['availability_status']}'),
                              if (f['emergency_beds_available'] != null)
                                Text('ER Beds Available: ${f['emergency_beds_available']}'),
                              if (f['capacity'] != null)
                                Text('Shelter Occupancy: ${f['current_occupancy']}/${f['capacity']}'),
                              Text(
                                f['contact_verified'] == true
                                    ? 'Verified Phone: ${f['contact_phone']}'
                                    : 'Contact pending official district verification.',
                                style: const TextStyle(fontSize: 11, color: Colors.grey),
                              ),
                              const SizedBox(height: 4),
                              ProvenanceChip(isSimulated: f['is_simulated'] == true),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}
