import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../core/theme/app_theme.dart';
import '../../localization/app_localizations.dart';
import '../providers/app_providers.dart';

class RiskBadge extends StatelessWidget {
  final String? level;
  final bool large;
  const RiskBadge({super.key, required this.level, this.large = false});

  @override
  Widget build(BuildContext context) {
    final label = (level ?? 'unknown').toUpperCase();
    final color = EarlyGuardColors.forRisk(level);
    return Container(
      padding: EdgeInsets.symmetric(horizontal: large ? 14 : 9, vertical: large ? 6 : 3),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.14),
        border: Border.all(color: color, width: 1.2),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(
          color: color,
          fontWeight: FontWeight.w800,
          fontSize: large ? 14 : 11,
          letterSpacing: 0.5,
        ),
      ),
    );
  }
}

/// Standardized transparency badge: LIVE | SIMULATED | CACHED | STALE | UNAVAILABLE
class ProvenanceChip extends StatelessWidget {
  final bool isSimulated;
  final String? freshness;
  final String? explicitStatus;
  const ProvenanceChip({super.key, this.isSimulated = false, this.freshness, this.explicitStatus});

  @override
  Widget build(BuildContext context) {
    final status = (explicitStatus ??
            (freshness == 'missing'
                ? 'UNAVAILABLE'
                : (freshness == 'stale'
                    ? 'STALE'
                    : (isSimulated ? 'SIMULATED' : 'LIVE'))))
        .toUpperCase();

    Color color;
    switch (status) {
      case 'LIVE':
        color = EarlyGuardColors.riskLow;
        break;
      case 'SIMULATED':
        color = const Color(0xFF0369A1);
        break;
      case 'STALE':
        color = EarlyGuardColors.riskModerate;
        break;
      case 'UNAVAILABLE':
        color = EarlyGuardColors.riskCritical;
        break;
      default:
        color = EarlyGuardColors.riskUnknown;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        'SOURCE: $status',
        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: color),
      ),
    );
  }
}

class StatusBanners extends ConsumerWidget {
  const StatusBanners({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = ref.watch(l10nProvider);
    final sync = ref.watch(syncProvider);
    return Container(
      width: double.infinity,
      color: sync.isOnline ? const Color(0xFF0F172A) : const Color(0xFF7F1D1D),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      child: Row(
        children: [
          Icon(sync.isOnline ? Icons.cloud_done : Icons.wifi_off, color: sync.isOnline ? Colors.tealAccent : Colors.amberAccent, size: 16),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              sync.isOnline
                  ? 'Online · Last sync: ${sync.lastSyncedAt ?? 'Just now'}${sync.pendingQueueCount > 0 ? ' · ${sync.pendingQueueCount} queued' : ''}'
                  : l10n.t('offline_banner'),
              style: const TextStyle(color: Colors.white, fontSize: 11),
              overflow: TextOverflow.ellipsis,
            ),
          ),
          if (sync.isOnline && sync.pendingQueueCount > 0)
            TextButton(
              onPressed: () => ref.read(syncProvider.notifier).syncNow(),
              child: Text(l10n.t('sync_now'), style: const TextStyle(color: Colors.amberAccent, fontWeight: FontWeight.bold, fontSize: 12)),
            ),
        ],
      ),
    );
  }
}
