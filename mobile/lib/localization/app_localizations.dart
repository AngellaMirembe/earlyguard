import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Extensible localization registry supporting English (en), Rutooro (ttj),
/// and Lhukonzo (lhx), designed to add Kiswahili, Luganda, French, etc. cleanly.
class AppLocalizations {
  final String langCode;
  const AppLocalizations(this.langCode);

  static const Map<String, String> supportedLanguages = {
    'en': 'English',
    'ttj': 'Rutooro',
    'lhx': 'Lhukonzo',
  };

  static const Map<String, Map<String, String>> _strings = {
    'en': {
      'app_name': 'EarlyGuard',
      'tagline': 'Warn Early. Get Help Fast.',
      'demo_banner': 'DEMO MODE — Simulated Rwenzori & Nyamwamba Data',
      'offline_banner': 'OFFLINE MODE — Showing cached data. Submissions queued for sync.',
      'nav_home': 'Home',
      'nav_map': 'Map',
      'nav_sos': 'SOS',
      'nav_alerts': 'Alerts',
      'nav_more': 'Modules',
      'login': 'Sign In',
      'register': 'Create Account',
      'overall_risk': 'Overall Local Risk',
      'flood_risk': 'Flood Risk',
      'landslide_risk': 'Landslide Risk',
      'road_safety': 'Road Safety',
      'quick_sos': 'Emergency SOS',
      'report_incident': 'Report Incident',
      'active_alerts': 'Active Warnings',
      'nearby_facilities': 'Nearby Facilities',
      'evacuation_centres': 'Evacuation Centres',
      'crash_cancel_title': 'SUSPECTED MOTORCYCLE CRASH',
      'im_safe_cancel': 'I AM SAFE — CANCEL ALARM',
      'send_sos_now': 'SEND EMERGENCY SOS NOW',
      'sos_disclaimer': 'Pressing SOS submits your request to EarlyGuard. It does not guarantee immediate physical arrival; watch status for responder acknowledgement.',
      'unknown_safety_note': 'Data unavailable — do NOT assume this location is safe.',
      'sync_now': 'Sync Now',
      'language': 'Language',
      'dark_mode': 'Dark Mode',
      'high_contrast': 'High Contrast Emergency UI',
      'logout': 'Sign Out',
    },
    'ttj': {
      'app_name': 'EarlyGuard',
      'tagline': 'Labura Bwangu. Tunga Obuyambi Bwangu.',
      'demo_banner': 'OMULINGO GW\'OKUGEZESA — Amakuru g\'okugezesa ga Rwenzori',
      'offline_banner': 'TOINE INTANEETI — Ebirikwolekwa biikire. Eby\'otuma biratwarwa bwanyima.',
      'nav_home': 'Eka',
      'nav_map': 'Maapu',
      'nav_sos': 'Obuyambi',
      'nav_alerts': 'Okulabura',
      'nav_more': 'Ebindi',
      'login': 'Taaha Omu',
      'register': 'Kora Akawunti',
      'overall_risk': 'Akabi Konka Omu Kiikaro',
      'flood_risk': 'Akabi K\'amaazi',
      'landslide_risk': 'Akabi K\'okugwa Kw\'ensozi',
      'road_safety': 'Oburinzi Ha Muhanda',
      'quick_sos': 'Saba Obuyambi Bwangu (SOS)',
      'report_incident': 'Manyisa Ekizibu',
      'active_alerts': 'Okulabura Okuliho',
      'nearby_facilities': 'Ebiikaro By\'obuyambi Haihi',
      'evacuation_centres': 'Ebiikaro By\'okwehungiraho',
      'crash_cancel_title': 'OKUTEEBEREZA BUTANDWA BWA BODA-BODA',
      'im_safe_cancel': 'NDI MURUNGI — SAZAAMU',
      'send_sos_now': 'TUMA OBUYAMBI BWANGU (SOS)',
      'sos_disclaimer': 'Okusaba SOS nikutuma obukwenda omu EarlyGuard. Kurora obuyambi nibuhika, lindirira okumanyisibwa kw\'abakonyezi.',
      'unknown_safety_note': 'Amakuru tigaroho — otateekereza ngu ekiikaro kiri omu burinzi.',
      'sync_now': 'Tuma Ebiikire Hati',
      'language': 'Orulimi',
      'dark_mode': 'Ekizima (Dark Mode)',
      'high_contrast': 'Endabika Y\'amaani',
      'logout': 'Ruga Omu',
    },
    'lhx': {
      'app_name': 'EarlyGuard',
      'tagline': 'Lhabukya Lhuba. Bana Obuyambi Lhuba.',
      'demo_banner': 'EMIKOLERE Y\'ERILENGESYA — Amakuru w\'erilengesya we Rwenzori',
      'offline_banner': 'SIHARI INTANEETI — Amakuru awabikire. Eby\'ukathuma bikendisyahika.',
      'nav_home': 'Eka',
      'nav_map': 'Emaapu',
      'nav_sos': 'Obuyambi',
      'nav_alerts': 'Erilhabukya',
      'nav_more': 'Ebindi',
      'login': 'Ingira',
      'register': 'Kola Akawunti',
      'overall_risk': 'Obubi Omo Mwanya',
      'flood_risk': 'Obubi Bw\'amaghetsi',
      'landslide_risk': 'Obubi Bw\'eritwika Ly\'ebitwa',
      'road_safety': 'Obuyambi Oko Nzira',
      'quick_sos': 'Saba Obuyambi Lhuba (SOS)',
      'report_incident': 'Bugha Ekitsibu',
      'active_alerts': 'Erilhabukya Eririho',
      'nearby_facilities': 'Emyanya Y\'obuyambi Hakuhi',
      'evacuation_centres': 'Emyanya Y\'eribisama',
      'crash_cancel_title': 'ERILHANGIRA EKITSIBU KY\'EPIPIIPI',
      'im_safe_cancel': 'NDI MUBUYA — SANGULHA',
      'send_sos_now': 'THUMA OBUYAMBI LHUBA (SOS)',
      'sos_disclaimer': 'Erithuma SOS rikahika oko EarlyGuard. Lhangira obuyambi bukahika omo nzira y\'erilhangira abayambi.',
      'unknown_safety_note': 'Amakuru syaliho — siwulengekaye ngoku omwanya awite obuholho.',
      'sync_now': 'Thuma Ebyabikire Lino',
      'language': 'Omubughe',
      'dark_mode': 'Omwirima (Dark Mode)',
      'high_contrast': 'Erilhangirika Kutsibu',
      'logout': 'Hulhuka',
    },
  };

  String t(String key) {
    return _strings[langCode]?[key] ?? _strings['en']?[key] ?? key;
  }
}

final languageProvider = StateProvider<String>((ref) => 'en');
final darkModeProvider = StateProvider<bool>((ref) => false);
final highContrastProvider = StateProvider<bool>((ref) => false);

final l10nProvider = Provider<AppLocalizations>((ref) {
  return AppLocalizations(ref.watch(languageProvider));
});
