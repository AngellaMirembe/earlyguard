class UserModel {
  final String id;
  final String email;
  final String phoneNumber;
  final String role;
  final String roleDisplay;
  final List<String> permissions;
  final bool isPhoneVerified;
  final bool isDemoAccount;
  final String fullName;
  final String preferredLanguage;
  final String? districtId;
  final String? communityName;
  final double? homeLat;
  final double? homeLng;
  final Map<String, dynamic>? motorcycle;

  const UserModel({
    required this.id,
    required this.email,
    required this.phoneNumber,
    required this.role,
    required this.roleDisplay,
    required this.permissions,
    required this.isPhoneVerified,
    required this.isDemoAccount,
    required this.fullName,
    required this.preferredLanguage,
    this.districtId,
    this.communityName,
    this.homeLat,
    this.homeLng,
    this.motorcycle,
  });

  bool hasPermission(String code) =>
      permissions.contains('system:all') || permissions.contains(code);

  factory UserModel.fromJson(Map<String, dynamic> json) {
    final profile = (json['profile'] as Map<String, dynamic>?) ?? {};
    return UserModel(
      id: json['id'] ?? '',
      email: json['email'] ?? '',
      phoneNumber: json['phone_number'] ?? '',
      role: json['role'] ?? 'community_member',
      roleDisplay: json['role_display'] ?? 'Community Member',
      permissions: List<String>.from(json['permissions'] ?? const []),
      isPhoneVerified: json['is_phone_verified'] == true,
      isDemoAccount: json['is_demo_account'] == true,
      fullName: profile['full_name'] ?? '',
      preferredLanguage: profile['preferred_language'] ?? 'en',
      districtId: profile['district_id'],
      communityName: profile['community_name'],
      homeLat: (profile['home_lat'] as num?)?.toDouble(),
      homeLng: (profile['home_lng'] as num?)?.toDouble(),
      motorcycle: json['motorcycle'] as Map<String, dynamic>?,
    );
  }
}
