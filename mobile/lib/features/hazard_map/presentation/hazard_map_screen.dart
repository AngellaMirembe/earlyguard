import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';

import '../../../config/app_config.dart';
import '../../../core/theme/app_theme.dart';
import '../../../shared/providers/app_providers.dart';

class HazardMapScreen extends ConsumerStatefulWidget {
  const HazardMapScreen({super.key});

  @override
  ConsumerState<HazardMapScreen> createState() => _HazardMapScreenState();
}

class _HazardMapScreenState extends ConsumerState<HazardMapScreen> {
  Map<String, dynamic> _layers = {};
  final Set<String> _activeLayers = {'stations', 'evacuation', 'facilities', 'incidents', 'black_spots'};
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _fetchMap();
  }

  Future<void> _fetchMap() async {
    setState(() => _loading = true);
    try {
      final res = await ref.read(apiClientProvider).dio.get('/hazards/map', queryParameters: {
        'layers': _activeLayers.join(','),
      });
      if (mounted) {
        setState(() {
          _layers = Map<String, dynamic>.from(res.data['layers'] ?? {});
          _loading = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  List<Marker> _buildMarkers() {
    final markers = <Marker>[];
    void addAll(String key, Color color, IconData icon) {
      final list = (_layers[key] as List?) ?? [];
      for (final item in list) {
        final lat = (item['lat'] as num?)?.toDouble();
        final lng = (item['lng'] as num?)?.toDouble();
        if (lat == null || lng == null) continue;
        markers.add(
          Marker(
            point: LatLng(lat, lng),
            width: 38,
            height: 38,
            child: GestureDetector(
              onTap: () => _showDetails(key, Map<String, dynamic>.from(item)),
              child: Container(
                decoration: BoxDecoration(
                  color: color,
                  shape: BoxShape.circle,
                  border: Border.all(color: Colors.white, width: 2),
                ),
                child: Icon(icon, color: Colors.white, size: 18),
              ),
            ),
          ),
        );
      }
    }

    if (_activeLayers.contains('stations')) addAll('stations', EarlyGuardColors.teal, Icons.sensors);
    if (_activeLayers.contains('evacuation')) addAll('evacuation', EarlyGuardColors.riskLow, Icons.night_shelter);
    if (_activeLayers.contains('facilities')) addAll('facilities', Colors.blue, Icons.local_hospital);
    if (_activeLayers.contains('black_spots')) addAll('black_spots', EarlyGuardColors.riskHigh, Icons.warning);
    if (_activeLayers.contains('incidents')) addAll('incidents', EarlyGuardColors.riskCritical, Icons.emergency);
    return markers;
  }

  void _showDetails(String layer, Map<String, dynamic> item) {
    showModalBottomSheet(
      context: context,
      builder: (_) => Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(item['name'] ?? item['title'] ?? 'Location', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
            const SizedBox(height: 6),
            Text('Layer: $layer · GPS: ${item['lat']}, ${item['lng']}'),
            if (item['status'] != null) Text('Status: ${item['status']}'),
            if (item['risk_level'] != null) Text('Risk Level: ${item['risk_level']}'),
            if (item['is_simulated'] == true)
              const Padding(
                padding: EdgeInsets.only(top: 6),
                child: Text('Data Source: SIMULATED', style: TextStyle(color: Color(0xFF0369A1), fontWeight: FontWeight.bold)),
              ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
          child: Row(
            children: ['stations', 'evacuation', 'facilities', 'incidents', 'black_spots'].map((layer) {
              final selected = _activeLayers.contains(layer);
              return Padding(
                padding: const EdgeInsets.only(right: 6),
                child: FilterChip(
                  label: Text(layer.replaceAll('_', ' ').toUpperCase(), style: const TextStyle(fontSize: 11)),
                  selected: selected,
                  onSelected: (v) {
                    setState(() => v ? _activeLayers.add(layer) : _activeLayers.remove(layer));
                    _fetchMap();
                  },
                ),
              );
            }).toList(),
          ),
        ),
        Expanded(
          child: _loading
              ? const Center(child: CircularProgressIndicator())
              : FlutterMap(
                  options: const MapOptions(
                    initialCenter: LatLng(0.42, 30.15),
                    initialZoom: 9.5,
                  ),
                  children: [
                    TileLayer(
                      urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                      userAgentPackageName: 'org.earlyguard.app',
                    ),
                    MarkerLayer(markers: _buildMarkers()),
                  ],
                ),
        ),
      ],
    );
  }
}
