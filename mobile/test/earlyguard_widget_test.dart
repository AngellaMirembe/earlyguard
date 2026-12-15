import 'package:earlyguard/core/theme/app_theme.dart';
import 'package:earlyguard/localization/app_localizations.dart';
import 'package:earlyguard/shared/models/user_model.dart';
import 'package:earlyguard/shared/widgets/earlyguard_widgets.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('EarlyGuard Localization (English, Rutooro, Lhukonzo)', () {
    test('returns localized tagline for all three supported languages', () {
      expect(const AppLocalizations('en').t('tagline'), 'Warn Early. Get Help Fast.');
      expect(const AppLocalizations('ttj').t('tagline'), contains('Labura'));
      expect(const AppLocalizations('lhx').t('tagline'), contains('Lhabukya'));
    });

    test('falls back safely to English for unsupported language codes', () {
      expect(const AppLocalizations('fr').t('app_name'), 'EarlyGuard');
    });
  });

  group('EarlyGuard Risk Color Mapping & RBAC UserModel', () {
    test('maps risk levels accurately and never treats unknown as green', () {
      expect(EarlyGuardColors.forRisk('low'), EarlyGuardColors.riskLow);
      expect(EarlyGuardColors.forRisk('moderate'), EarlyGuardColors.riskModerate);
      expect(EarlyGuardColors.forRisk('high'), EarlyGuardColors.riskHigh);
      expect(EarlyGuardColors.forRisk('critical'), EarlyGuardColors.riskCritical);
      expect(EarlyGuardColors.forRisk('unknown'), EarlyGuardColors.riskUnknown);
      expect(EarlyGuardColors.forRisk(null), isNot(EarlyGuardColors.riskLow));
    });

    test('parses UserModel permissions accurately', () {
      final admin = UserModel.fromJson({
        'id': 'u1',
        'email': 'admin@earlyguard.demo',
        'phone_number': '+256700100007',
        'role': 'system_admin',
        'role_display': 'System Administrator',
        'permissions': ['system:all'],
        'profile': {'full_name': 'Admin', 'preferred_language': 'en'},
      });
      expect(admin.hasPermission('alerts:publish'), isTrue);
      expect(admin.hasPermission('any:perm'), isTrue);
    });
  });

  testWidgets('RiskBadge renders uppercase label', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: RiskBadge(level: 'critical', large: true))),
    );
    expect(find.text('CRITICAL'), findsOneWidget);
  });
}
