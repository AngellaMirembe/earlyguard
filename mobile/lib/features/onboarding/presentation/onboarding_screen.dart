import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../localization/app_localizations.dart';
import '../../../shared/providers/app_providers.dart';

class OnboardingScreen extends ConsumerStatefulWidget {
  const OnboardingScreen({super.key});

  @override
  ConsumerState<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends ConsumerState<OnboardingScreen> {
  final PageController _controller = PageController();
  int _page = 0;
  bool _privacyAccepted = true;
  bool _locationConsent = true;

  final List<Map<String, dynamic>> _slides = const [
    {
      'icon': Icons.sensors,
      'stage': 'DETECT',
      'title': 'Continuous Multi-Hazard Sensing',
      'body': 'River gauges, hillside slope monitors, boda-boda crash devices and community reports detect hazards early across the Rwenzori region and beyond.',
    },
    {
      'icon': Icons.auto_graph,
      'stage': 'PREDICT',
      'title': 'Edge-First AI Risk Forecasting',
      'body': 'Hybrid physics-and-AI models estimate 1–6 hour flood peaks, saturated landslide slopes and motorcycle crash severity — even during internet outages.',
    },
    {
      'icon': Icons.campaign,
      'stage': 'WARN',
      'title': 'Multilingual Last-Mile Warnings',
      'body': 'Receive clear action guidance in English, Rutooro and Lhukonzo via push alerts, SMS, voice calls, USSD and community sirens.',
    },
    {
      'icon': Icons.medical_services,
      'stage': 'RESPOND',
      'title': 'Rapid Responder Coordination',
      'body': 'Connect directly to Red Cross, ambulances, hospitals, traffic police and nearby evacuation centres with transparent status tracking.',
    },
  ];

  Future<void> _complete() async {
    if (!_privacyAccepted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please accept the privacy & data notice to continue.')),
      );
      return;
    }
    await ref.read(secureStorageProvider).setOnboarded(true);
    if (mounted) context.go('/login');
  }

  @override
  Widget build(BuildContext context) {
    final lang = ref.watch(languageProvider);
    final l10n = ref.watch(l10nProvider);
    return Scaffold(
      backgroundColor: EarlyGuardColors.navy,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Container(
                        width: 40,
                        height: 40,
                        decoration: BoxDecoration(
                          color: EarlyGuardColors.teal,
                          borderRadius: BorderRadius.circular(10),
                        ),
                        alignment: Alignment.center,
                        child: const Text('EG', style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 16)),
                      ),
                      const SizedBox(width: 10),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(l10n.t('app_name'), style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w800)),
                          Text(l10n.t('tagline'), style: const TextStyle(color: Colors.white70, fontSize: 11)),
                        ],
                      ),
                    ],
                  ),
                  DropdownButton<String>(
                    value: lang,
                    dropdownColor: EarlyGuardColors.navySurface,
                    style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600),
                    underline: const SizedBox(),
                    items: AppLocalizations.supportedLanguages.entries
                        .map((e) => DropdownMenuItem(value: e.key, child: Text(e.value)))
                        .toList(),
                    onChanged: (v) {
                      if (v != null) ref.read(languageProvider.notifier).state = v;
                    },
                  ),
                ],
              ),
              Expanded(
                child: PageView.builder(
                  controller: _controller,
                  itemCount: _slides.length,
                  onPageChanged: (i) => setState(() => _page = i),
                  itemBuilder: (_, i) {
                    final s = _slides[i];
                    return Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Container(
                          width: 96,
                          height: 96,
                          decoration: BoxDecoration(
                            color: EarlyGuardColors.teal.withValues(alpha: 0.2),
                            shape: BoxShape.circle,
                          ),
                          child: Icon(s['icon'] as IconData, color: EarlyGuardColors.teal, size: 48),
                        ),
                        const SizedBox(height: 18),
                        Chip(
                          label: Text(s['stage'], style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800)),
                          backgroundColor: EarlyGuardColors.teal,
                        ),
                        const SizedBox(height: 14),
                        Text(
                          s['title'],
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 12),
                        Text(
                          s['body'],
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: Colors.white70, fontSize: 15, height: 1.45),
                        ),
                      ],
                    );
                  },
                ),
              ),
              // Privacy & Location Consent Card on final slide
              if (_page == _slides.length - 1)
                Card(
                  color: EarlyGuardColors.navySurface,
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Column(
                      children: [
                        CheckboxListTile(
                          value: _privacyAccepted,
                          onChanged: (v) => setState(() => _privacyAccepted = v ?? false),
                          title: const Text('I accept the Privacy Notice (Uganda DPPA 2019 aligned)', style: TextStyle(color: Colors.white, fontSize: 13)),
                          subtitle: const Text('Victim identity is restricted to assigned responders & health facilities.', style: TextStyle(color: Colors.white60, fontSize: 11)),
                          controlAffinity: ListTileControlAffinity.leading,
                          dense: true,
                        ),
                        CheckboxListTile(
                          value: _locationConsent,
                          onChanged: (v) => setState(() => _locationConsent = v ?? false),
                          title: const Text('Allow purpose-limited GPS during emergencies & local risk checks', style: TextStyle(color: Colors.white, fontSize: 13)),
                          controlAffinity: ListTileControlAffinity.leading,
                          dense: true,
                        ),
                      ],
                    ),
                  ),
                ),
              const SizedBox(height: 12),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: List.generate(
                  _slides.length,
                  (i) => Container(
                    margin: const EdgeInsets.symmetric(horizontal: 4),
                    width: _page == i ? 24 : 8,
                    height: 8,
                    decoration: BoxDecoration(
                      color: _page == i ? EarlyGuardColors.teal : Colors.white24,
                      borderRadius: BorderRadius.circular(99),
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.teal, foregroundColor: Colors.white),
                  onPressed: () {
                    if (_page < _slides.length - 1) {
                      _controller.nextPage(duration: const Duration(milliseconds: 280), curve: Curves.easeOut);
                    } else {
                      _complete();
                    }
                  },
                  child: Text(_page < _slides.length - 1 ? 'Continue' : 'Get Started'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
