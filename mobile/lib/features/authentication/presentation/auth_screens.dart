import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../localization/app_localizations.dart';
import '../../../shared/providers/app_providers.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _idCtrl = TextEditingController();
  final _pwCtrl = TextEditingController();

  Future<void> _submit() async {
    final ok = await ref.read(authProvider.notifier).login(_idCtrl.text.trim(), _pwCtrl.text);
    if (ok && mounted) context.go('/home');
  }

  @override
  Widget build(BuildContext context) {
    final auth = ref.watch(authProvider);
    final l10n = ref.watch(l10nProvider);
    return Scaffold(
      appBar: AppBar(title: Text('${l10n.t('app_name')} — ${l10n.t('login')}')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Icon(Icons.shield_outlined, size: 64, color: EarlyGuardColors.teal),
            const SizedBox(height: 8),
            Text(l10n.t('tagline'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 20),
            TextField(
              controller: _idCtrl,
              decoration: const InputDecoration(labelText: 'Username, Email or Phone (+256...)', prefixIcon: Icon(Icons.person)),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _pwCtrl,
              obscureText: true,
              decoration: const InputDecoration(labelText: 'Password', prefixIcon: Icon(Icons.lock)),
            ),
            if (auth.error != null) ...[
              const SizedBox(height: 10),
              Text(auth.error!, style: const TextStyle(color: EarlyGuardColors.riskCritical, fontSize: 13)),
            ],
            const SizedBox(height: 18),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.teal, foregroundColor: Colors.white),
              onPressed: auth.loading ? null : _submit,
              child: auth.loading ? const CircularProgressIndicator(color: Colors.white) : Text(l10n.t('login')),
            ),
            const SizedBox(height: 12),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                TextButton(onPressed: () => context.push('/register'), child: Text(l10n.t('register'))),
                TextButton(onPressed: () => context.push('/forgot-password'), child: const Text('Forgot Password?')),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class RegisterScreen extends ConsumerStatefulWidget {
  const RegisterScreen({super.key});

  @override
  ConsumerState<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends ConsumerState<RegisterScreen> {
  final _nameCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController(text: '+256');
  final _pwCtrl = TextEditingController();
  String _role = 'community_member';
  String _lang = 'en';
  bool _locConsent = true;

  @override
  Widget build(BuildContext context) {
    final auth = ref.watch(authProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Create EarlyGuard Account')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextField(controller: _nameCtrl, decoration: const InputDecoration(labelText: 'Full Name')),
            const SizedBox(height: 12),
            TextField(controller: _emailCtrl, decoration: const InputDecoration(labelText: 'Email Address')),
            const SizedBox(height: 12),
            TextField(controller: _phoneCtrl, decoration: const InputDecoration(labelText: 'Phone Number (E.164, e.g. +2567...)')),
            const SizedBox(height: 12),
            TextField(controller: _pwCtrl, obscureText: true, decoration: const InputDecoration(labelText: 'Password (min 8 characters)')),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              value: _role,
              decoration: const InputDecoration(labelText: 'Role'),
              items: const [
                DropdownMenuItem(value: 'community_member', child: Text('Community Member')),
                DropdownMenuItem(value: 'boda_rider', child: Text('Boda-Boda Rider')),
              ],
              onChanged: (v) => setState(() => _role = v ?? 'community_member'),
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              value: _lang,
              decoration: const InputDecoration(labelText: 'Alert Language'),
              items: AppLocalizations.supportedLanguages.entries
                  .map((e) => DropdownMenuItem(value: e.key, child: Text(e.value)))
                  .toList(),
              onChanged: (v) => setState(() => _lang = v ?? 'en'),
            ),
            SwitchListTile(
              value: _locConsent,
              onChanged: (v) => setState(() => _locConsent = v),
              title: const Text('Allow purpose-limited GPS sharing during emergencies'),
            ),
            const SizedBox(height: 12),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.teal, foregroundColor: Colors.white),
              onPressed: auth.loading
                  ? null
                  : () async {
                      final ok = await ref.read(authProvider.notifier).register(
                            email: _emailCtrl.text.trim(),
                            phone: _phoneCtrl.text.trim(),
                            password: _pwCtrl.text,
                            fullName: _nameCtrl.text.trim(),
                            role: _role,
                            language: _lang,
                            locationConsent: _locConsent,
                          );
                      if (ok && mounted) context.go('/home');
                    },
              child: const Text('Register & Continue'),
            ),
          ],
        ),
      ),
    );
  }
}

class ForgotPasswordScreen extends ConsumerStatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  ConsumerState<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends ConsumerState<ForgotPasswordScreen> {
  final _identCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _codeCtrl = TextEditingController();
  final _newPwCtrl = TextEditingController();
  String? _statusMsg;

  @override
  Widget build(BuildContext context) {
    final api = ref.read(apiClientProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Password Recovery & OTP')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextField(controller: _identCtrl, decoration: const InputDecoration(labelText: 'Email or Phone Number')),
            const SizedBox(height: 10),
            ElevatedButton(
              onPressed: () async {
                final res = await api.dio.post('/auth/password/forgot', data: {'identifier': _identCtrl.text.trim()});
                setState(() {
                  _statusMsg = 'Reset request sent. Dev code: ${res.data['dev_reset_code'] ?? 'check SMS'}';
                  if (res.data['phone_number'] != null) _phoneCtrl.text = res.data['phone_number'];
                  if (res.data['dev_reset_code'] != null) _codeCtrl.text = res.data['dev_reset_code'];
                });
              },
              child: const Text('Request Recovery OTP'),
            ),
            const Divider(height: 32),
            TextField(controller: _phoneCtrl, decoration: const InputDecoration(labelText: 'Phone Number')),
            const SizedBox(height: 10),
            TextField(controller: _codeCtrl, decoration: const InputDecoration(labelText: '6-Digit OTP Code')),
            const SizedBox(height: 10),
            TextField(controller: _newPwCtrl, obscureText: true, decoration: const InputDecoration(labelText: 'New Password')),
            const SizedBox(height: 12),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: EarlyGuardColors.teal, foregroundColor: Colors.white),
              onPressed: () async {
                await api.dio.post('/auth/password/reset', data: {
                  'phone_number': _phoneCtrl.text.trim(),
                  'code': _codeCtrl.text.trim(),
                  'new_password': _newPwCtrl.text,
                });
                setState(() => _statusMsg = 'Password reset complete. You may now sign in.');
              },
              child: const Text('Reset Password'),
            ),
            if (_statusMsg != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(_statusMsg!)),
          ],
        ),
      ),
    );
  }
}
