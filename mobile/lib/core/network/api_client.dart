import 'package:dio/dio.dart';
import '../../config/app_config.dart';
import '../storage/secure_storage.dart';

class ApiClient {
  final Dio dio;
  final SecureTokenStorage storage;
  bool _isRefreshing = false;

  ApiClient(this.storage)
      : dio = Dio(BaseOptions(
          baseUrl: AppConfig.apiBaseUrl,
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 15),
          headers: {'Content-Type': 'application/json'},
        )) {
    dio.interceptors.add(InterceptorsWrapper(
      onRequest: (options, handler) async {
        final token = await storage.getAccessToken();
        if (token != null && token.isNotEmpty) {
          options.headers['Authorization'] = 'Bearer $token';
        }
        handler.next(options);
      },
      onError: (error, handler) async {
        if (error.response?.statusCode == 401 && !_isRefreshing) {
          final refresh = await storage.getRefreshToken();
          if (refresh != null && refresh.isNotEmpty) {
            _isRefreshing = true;
            try {
              final refreshDio = Dio(BaseOptions(baseUrl: AppConfig.apiBaseUrl));
              final resp = await refreshDio.post('/auth/refresh', data: {'refresh_token': refresh});
              final newAccess = resp.data['access_token'] as String;
              final newRefresh = resp.data['refresh_token'] as String;
              await storage.saveTokens(newAccess, newRefresh);
              error.requestOptions.headers['Authorization'] = 'Bearer $newAccess';
              final retried = await dio.fetch(error.requestOptions);
              _isRefreshing = false;
              return handler.resolve(retried);
            } catch (_) {
              _isRefreshing = false;
              await storage.clearTokens();
            }
          }
        }
        handler.next(error);
      },
    ));
  }
}
