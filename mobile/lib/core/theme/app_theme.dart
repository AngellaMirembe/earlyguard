import 'package:flutter/material.dart';

class EarlyGuardColors {
  static const Color navy = Color(0xFF0B1F3A);
  static const Color navySurface = Color(0xFF13294B);
  static const Color teal = Color(0xFF0D9488);
  static const Color lightBg = Color(0xFFF4F7FB);
  static const Color darkBg = Color(0xFF0A1220);

  // Standardized risk palette
  static const Color riskLow = Color(0xFF16A34A);
  static const Color riskModerate = Color(0xFFD97706);
  static const Color riskHigh = Color(0xFFEA580C);
  static const Color riskCritical = Color(0xFFDC2626);
  static const Color riskUnknown = Color(0xFF64748B);

  static Color forRisk(String? level) {
    switch ((level ?? '').toLowerCase()) {
      case 'low':
        return riskLow;
      case 'moderate':
        return riskModerate;
      case 'high':
        return riskHigh;
      case 'critical':
        return riskCritical;
      default:
        return riskUnknown;
    }
  }
}

class AppTheme {
  static ThemeData light({bool highContrast = false}) {
    final scheme = ColorScheme.fromSeed(
      seedColor: EarlyGuardColors.teal,
      primary: highContrast ? Colors.black : EarlyGuardColors.navy,
      secondary: EarlyGuardColors.teal,
      error: EarlyGuardColors.riskCritical,
      brightness: Brightness.light,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: highContrast ? Colors.white : EarlyGuardColors.lightBg,
      appBarTheme: AppBarTheme(
        backgroundColor: EarlyGuardColors.navy,
        foregroundColor: Colors.white,
        elevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        elevation: 1,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(14),
          side: BorderSide(
            color: highContrast ? Colors.black : const Color(0xFFE2E8F0),
            width: highContrast ? 1.5 : 1,
          ),
        ),
        color: Colors.white,
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          minimumSize: const Size(48, 52), // Large accessible touch targets
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }

  static ThemeData dark({bool highContrast = false}) {
    final scheme = ColorScheme.fromSeed(
      seedColor: EarlyGuardColors.teal,
      primary: EarlyGuardColors.teal,
      secondary: const Color(0xFF38BDF8),
      error: EarlyGuardColors.riskCritical,
      brightness: Brightness.dark,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: highContrast ? Colors.black : EarlyGuardColors.darkBg,
      appBarTheme: const AppBarTheme(
        backgroundColor: EarlyGuardColors.navy,
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      cardTheme: CardThemeData(
        elevation: 1,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(14),
          side: BorderSide(
            color: highContrast ? Colors.white70 : const Color(0xFF24344D),
            width: highContrast ? 1.5 : 1,
          ),
        ),
        color: const Color(0xFF131F33),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          minimumSize: const Size(48, 52),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: const Color(0xFF131F33),
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }
}
