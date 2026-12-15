class AppConfig {
  /// Override at build time with:
  /// flutter build apk --dart-define=API_BASE_URL=https://api.earlyguard.org/api/v1
  /// For Android emulator pointing to local FastAPI: http://10.0.2.2:8000/api/v1
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api/v1',
  );

  static const String defaultCountryCode = 'UG';
  static const String defaultTimezone = 'Africa/Kampala';
  static const double defaultLat = 0.1833;
  static const double defaultLng = 30.0833;
}
