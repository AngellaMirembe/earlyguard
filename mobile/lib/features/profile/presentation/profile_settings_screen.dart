import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../localization/app_localizations.dart';
import '../../../shared/providers/app_providers.dart';

class ModulesAndProfileScreen extends ConsumerWidget {
  const ModulesAndProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(authProvider).user;
    final l10n = ref.watch(l10nProvider);
    final lang = ref.watch(languageProvider);
    final darkMode = ref.watch(darkModeProvider);
    final highContrast = ref.watch(highContrastProvider);
    final sync = ref.watch(syncProvider);

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: ListTile(
            leading: const CircleAvatar(backgroundColor: EarlyGuardColors.navy, child: Icon(Icons.person, color: Colors.white)),
            title: Text(user?.fullName ?? 'EarlyGuard User', style: const TextStyle(fontWeight: FontWeight.w800)),
            subtitle: Text('${user?.roleDisplay ?? ''} · ${user?.email ?? ''}'),
          ),
        ),
        const SizedBox(height: 12),
        const Text('EarlyGuard Hazard & Safety Modules', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
        const SizedBox(height: 6),
        Card(
          child: Column(
            children: [
              ListTile(leading: const Icon(Icons.water, color: EarlyGuardColors.teal), title: const Text('Flood Monitoring (River Nyamwamba)'), trailing: const Icon(Icons.chevron_right), onTap: () => context.push('/flood')),
              const Divider(height: 1),
              ListTile(leading: const Icon(Icons.landscape, color: EarlyGuardColors.riskHigh), title: const Text('Landslide & Slope Monitoring'), trailing: const Icon(Icons.chevron_right), onTap: () => context.push('/landslide')),
              const Divider(height: 1),
              ListTile(leading: const Icon(Icons.two_wheeler, color: EarlyGuardColors.riskCritical), title: const Text('Road Safety & Crash Detection'), trailing: const Icon(Icons.chevron_right), onTap: () => context.push('/road-safety')),
              const Divider(height: 1),
              ListTile(leading: const Icon(Icons.report_problem, color: EarlyGuardColors.riskModerate), title: const Text('Report Community Incident'), trailing: const Icon(Icons.chevron_right), onTap: () => context.push('/report')),
              const Divider(height: 1),
              ListTile(leading: const Icon(Icons.local_hospital, color: Colors.blue), title: const Text('Hospitals, Police & Evacuation Centres'), trailing: const Icon(Icons.chevron_right), onTap: () => context.push('/facilities')),
            ],
          ),
        ),
        const SizedBox(height: 12),

        // Role-Aware Authority & Responder Modules
        if (user != null && (user.hasPermission('responder:assignments') || user.hasPermission('analytics:read'))) ...[
          const Text('Responder & Authority Operations', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
          const SizedBox(height: 6),
          Card(
            child: Column(
              children: [
                if (user.role == 'emergency_responder' || user.role == 'police_officer' || user.role == 'district_admin' || user.role == 'system_admin')
                  ListTile(
                    leading: const Icon(Icons.medical_services, color: EarlyGuardColors.riskCritical),
                    title: const Text('Responder Dispatch Console'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.push('/responder'),
                  ),
                if (user.hasPermission('analytics:read'))
                  ListTile(
                    leading: const Icon(Icons.admin_panel_settings, color: EarlyGuardColors.navy),
                    title: const Text('District Authority & Huawei Status'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.push('/district-admin'),
                  ),
                if (user.hasPermission('scenarios:simulate'))
                  ListTile(
                    leading: const Icon(Icons.science, color: EarlyGuardColors.teal),
                    title: const Text('Emergency Scenario Simulator'),
                    subtitle: const Text('Exercise DETECT → PREDICT → WARN → RESPOND'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.push('/demo'),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 12),
        ],

        // Accessibility, Localization & Offline Sync Settings
        const Text('Preferences & Offline Sync', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
        const SizedBox(height: 6),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(Icons.translate),
                title: Text(l10n.t('language')),
                trailing: DropdownButton<String>(
                  value: lang,
                  underline: const SizedBox(),
                  items: AppLocalizations.supportedLanguages.entries
                      .map((e) => DropdownMenuItem(value: e.key, child: Text(e.value)))
                      .toList(),
                  onChanged: (v) {
                    if (v != null) ref.read(languageProvider.notifier).state = v;
                  },
                ),
              ),
              SwitchListTile(
                secondary: const Icon(Icons.dark_mode),
                title: Text(l10n.t('dark_mode')),
                value: darkMode,
                onChanged: (v) => ref.read(darkModeProvider.notifier).state = v,
              ),
              SwitchListTile(
                secondary: const Icon(Icons.contrast),
                title: Text(l10n.t('high_contrast')),
                value: highContrast,
                onChanged: (v) => ref.read(highContrastProvider.notifier).state = v,
              ),
              ListTile(
                leading: const Icon(Icons.sync),
                title: const Text('Offline Sync Queue'),
                subtitle: Text('Pending: ${sync.pendingQueueCount} · Last synced: ${sync.lastSyncedAt ?? 'Not yet'}'),
                trailing: TextButton(
                  onPressed: () => ref.read(syncProvider.notifier).syncNow(),
                  child: Text(l10n.t('sync_now')),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        OutlinedButton.icon(
          onPressed: () async {
            await ref.read(authProvider.notifier).logout();
            if (context.mounted) context.go('/login');
          },
          icon: const Icon(Icons.logout, color: EarlyGuardColors.riskCritical),
          label: Text(l10n.t('logout'), style: const TextStyle(color: EarlyGuardColors.riskCritical)),
        ),
      ],
    );
  }
}
