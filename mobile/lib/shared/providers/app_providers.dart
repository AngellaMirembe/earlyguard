import 'dart:async';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/network/api_client.dart';
import '../../core/storage/local_database.dart';
import '../../core/storage/secure_storage.dart';
import '../../localization/app_localizations.dart';
import '../models/user_model.dart';

final secureStorageProvider = Provider<SecureTokenStorage>((ref) => SecureTokenStorage());
final localDbProvider = Provider<LocalOfflineDatabase>((ref) => LocalOfflineDatabase());
final apiClientProvider = Provider<ApiClient>((ref) => ApiClient(ref.watch(secureStorageProvider)));

class ConnectivitySyncState {
  final bool isOnline;
  final int pendingQueueCount;
  final String? lastSyncedAt;
  final bool isSyncing;

  const ConnectivitySyncState({
    this.isOnline = true,
    this.pendingQueueCount = 0,
    this.lastSyncedAt,
    this.isSyncing = false,
  });

  ConnectivitySyncState copyWith({
    bool? isOnline,
    int? pendingQueueCount,
    String? lastSyncedAt,
    bool? isSyncing,
  }) =>
      ConnectivitySyncState(
        isOnline: isOnline ?? this.isOnline,
        pendingQueueCount: pendingQueueCount ?? this.pendingQueueCount,
        lastSyncedAt: lastSyncedAt ?? this.lastSyncedAt,
        isSyncing: isSyncing ?? this.isSyncing,
      );
}

class SyncController extends StateNotifier<ConnectivitySyncState> {
  final ApiClient api;
  final LocalOfflineDatabase localDb;
  StreamSubscription? _connSub;

  SyncController(this.api, this.localDb) : super(const ConnectivitySyncState()) {
    _init();
  }

  Future<void> _init() async {
    final pending = await localDb.pendingCount();
    state = state.copyWith(pendingQueueCount: pending);
    _connSub = Connectivity().onConnectivityChanged.listen((results) {
      final online = results.any((r) => r != ConnectivityResult.none);
      final wasOffline = !state.isOnline;
      state = state.copyWith(isOnline: online);
      if (online && wasOffline) {
        syncNow();
      }
    });
  }

  Future<void> refreshQueueCount() async {
    final cnt = await localDb.pendingCount();
    state = state.copyWith(pendingQueueCount: cnt);
  }

  Future<Map<String, dynamic>?> syncNow() async {
    if (state.isSyncing) return null;
    state = state.copyWith(isSyncing: true);
    try {
      final mutations = await localDb.pendingMutations();
      final res = await api.dio.post('/sync/batch', data: {'mutations': mutations});
      final results = (res.data['mutation_results'] as List?) ?? [];
      for (final r in results) {
        if (r['status'] == 'applied' || r['status'] == 'already_synced') {
          await localDb.markSynced(r['client_mutation_id']);
        }
      }
      final snapshot = res.data['cache_snapshot'] as Map<String, dynamic>?;
      if (snapshot != null) {
        if (snapshot['dashboard'] != null) {
          await localDb.putCache('dashboard', Map<String, dynamic>.from(snapshot['dashboard']));
        }
        if (snapshot['evacuation_centres'] != null) {
          await localDb.putCache('evacuation_centres', {'items': snapshot['evacuation_centres']});
        }
      }
      final remaining = await localDb.pendingCount();
      state = state.copyWith(
        isOnline: true,
        isSyncing: false,
        pendingQueueCount: remaining,
        lastSyncedAt: res.data['synced_at']?.toString(),
      );
      return Map<String, dynamic>.from(res.data);
    } catch (_) {
      state = state.copyWith(isSyncing: false, isOnline: false);
      return null;
    }
  }

  @override
  void dispose() {
    _connSub?.cancel();
    super.dispose();
  }
}

final syncProvider = StateNotifierProvider<SyncController, ConnectivitySyncState>((ref) {
  return SyncController(ref.watch(apiClientProvider), ref.watch(localDbProvider));
});

class AuthState {
  final UserModel? user;
  final bool loading;
  final bool initialized;
  final String? error;

  const AuthState({this.user, this.loading = false, this.initialized = false, this.error});

  bool get isAuthenticated => user != null;
}

class AuthController extends StateNotifier<AuthState> {
  final ApiClient api;
  final SecureTokenStorage storage;
  final Ref ref;

  AuthController(this.api, this.storage, this.ref) : super(const AuthState()) {
    restoreSession();
  }

  Future<void> restoreSession() async {
    final token = await storage.getAccessToken();
    if (token == null || token.isEmpty) {
      state = const AuthState(initialized: true);
      return;
    }
    try {
      final res = await api.dio.get('/auth/me');
      final u = UserModel.fromJson(Map<String, dynamic>.from(res.data));
      ref.read(languageProvider.notifier).state = u.preferredLanguage;
      state = AuthState(user: u, initialized: true);
    } catch (_) {
      await storage.clearTokens();
      state = const AuthState(initialized: true);
    }
  }

  Future<bool> login(String identifier, String password) async {
    state = const AuthState(loading: true, initialized: true);
    try {
      final res = await api.dio.post('/auth/login', data: {
        'identifier': identifier,
        'password': password,
      });
      await storage.saveTokens(res.data['access_token'], res.data['refresh_token']);
      final u = UserModel.fromJson(Map<String, dynamic>.from(res.data['user']));
      ref.read(languageProvider.notifier).state = u.preferredLanguage;
      state = AuthState(user: u, initialized: true);
      return true;
    } catch (e) {
      state = AuthState(initialized: true, error: e.toString());
      return false;
    }
  }

  Future<bool> register({
    required String email,
    required String phone,
    required String password,
    required String fullName,
    required String role,
    required String language,
    bool locationConsent = true,
  }) async {
    state = const AuthState(loading: true, initialized: true);
    try {
      final res = await api.dio.post('/auth/register', data: {
        'email': email,
        'phone_number': phone,
        'password': password,
        'full_name': fullName,
        'role': role,
        'preferred_language': language,
        'privacy_accepted': true,
        'location_consent': locationConsent,
      });
      await storage.saveTokens(res.data['access_token'], res.data['refresh_token']);
      final u = UserModel.fromJson(Map<String, dynamic>.from(res.data['user']));
      ref.read(languageProvider.notifier).state = u.preferredLanguage;
      state = AuthState(user: u, initialized: true);
      return true;
    } catch (e) {
      state = AuthState(initialized: true, error: e.toString());
      return false;
    }
  }

  Future<void> logout() async {
    final rt = await storage.getRefreshToken();
    if (rt != null) {
      try {
        await api.dio.post('/auth/logout', data: {'refresh_token': rt});
      } catch (_) {}
    }
    await storage.clearTokens();
    state = const AuthState(initialized: true);
  }
}

final authProvider = StateNotifierProvider<AuthController, AuthState>((ref) {
  return AuthController(ref.watch(apiClientProvider), ref.watch(secureStorageProvider), ref);
});
