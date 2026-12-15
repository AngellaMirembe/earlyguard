import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class SecureTokenStorage {
  static const _accessKey = 'eg_access_token';
  static const _refreshKey = 'eg_refresh_token';
  static const _onboardedKey = 'eg_onboarded';

  final FlutterSecureStorage _storage = const FlutterSecureStorage(
    aOptions: AndroidOptions(encryptedSharedPreferences: true),
  );

  Future<void> saveTokens(String access, String refresh) async {
    await _storage.write(key: _accessKey, value: access);
    await _storage.write(key: _refreshKey, value: refresh);
  }

  Future<String?> getAccessToken() => _storage.read(key: _accessKey);
  Future<String?> getRefreshToken() => _storage.read(key: _refreshKey);

  Future<void> clearTokens() async {
    await _storage.delete(key: _accessKey);
    await _storage.delete(key: _refreshKey);
  }

  Future<void> setOnboarded(bool value) => _storage.write(key: _onboardedKey, value: value ? '1' : '0');
  Future<bool> isOnboarded() async => (await _storage.read(key: _onboardedKey)) == '1';
}
