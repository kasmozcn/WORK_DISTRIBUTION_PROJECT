import 'package:flutter/material.dart';

class GorevColors {
  static const forestDark = Color(0xFF162E1F);
  static const forestMid = Color(0xFF21422E);
  static const limeAccent = Color(0xFFC6EB57);
  static const limeSoft = Color(0xFFE9F5C2);
  static const canvas = Color(0xFFF4F5F0);
  static const surface = Color(0xFFFFFFFF);
  static const columnBg = Color(0xFFE7EAE0);
  static const border = Color(0xFFD5DACD);
  static const textPrimary = Color(0xFF142218);
  static const textSecondary = Color(0xFF47544B);
  static const dangerBg = Color(0xFFFDE8E6);
  static const dangerText = Color(0xFF9B1C1C);
  static const warningBg = Color(0xFFFEF3C7);
  static const warningText = Color(0xFF78350F);
  static const viewerBannerBg = Color(0xFFE8ECE5);
}

ThemeData buildGorevAkisTheme() {
  const colorScheme = ColorScheme(
    brightness: Brightness.light,
    primary: GorevColors.forestDark,
    onPrimary: Colors.white,
    secondary: GorevColors.limeAccent,
    onSecondary: GorevColors.forestDark,
    error: GorevColors.dangerText,
    onError: Colors.white,
    surface: GorevColors.surface,
    onSurface: GorevColors.textPrimary,
  );

  return ThemeData(
    useMaterial3: true,
    colorScheme: colorScheme,
    scaffoldBackgroundColor: GorevColors.canvas,
    materialTapTargetSize: MaterialTapTargetSize.padded,
    appBarTheme: const AppBarTheme(
      backgroundColor: GorevColors.canvas,
      foregroundColor: GorevColors.textPrimary,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: TextStyle(
        color: GorevColors.textPrimary,
        fontSize: 20,
        fontWeight: FontWeight.w700,
      ),
    ),
    cardTheme: CardThemeData(
      color: GorevColors.surface,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: const BorderSide(color: GorevColors.border, width: 1),
      ),
      margin: EdgeInsets.zero,
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        minimumSize: const Size(44, 48),
        backgroundColor: GorevColors.forestDark,
        foregroundColor: Colors.white,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(44, 44),
        foregroundColor: GorevColors.textPrimary,
        side: const BorderSide(color: GorevColors.border, width: 1.2),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        minimumSize: const Size(44, 44),
        foregroundColor: GorevColors.forestDark,
        textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
      ),
    ),
    iconButtonTheme: IconButtonThemeData(
      style: IconButton.styleFrom(
        minimumSize: const Size(44, 44),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: const Color(0xFFEBECE7),
      labelStyle: const TextStyle(color: GorevColors.textPrimary, fontWeight: FontWeight.w600),
      hintStyle: const TextStyle(color: GorevColors.textSecondary),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: GorevColors.border),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: GorevColors.border),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: GorevColors.forestDark, width: 2),
      ),
    ),
    textTheme: const TextTheme(
      headlineMedium: TextStyle(
        color: GorevColors.textPrimary,
        fontSize: 26,
        fontWeight: FontWeight.w800,
      ),
      titleLarge: TextStyle(
        color: GorevColors.textPrimary,
        fontSize: 20,
        fontWeight: FontWeight.w700,
      ),
      titleMedium: TextStyle(
        color: GorevColors.textPrimary,
        fontSize: 16,
        fontWeight: FontWeight.w700,
      ),
      bodyLarge: TextStyle(
        color: GorevColors.textPrimary,
        fontSize: 15,
      ),
      bodyMedium: TextStyle(
        color: GorevColors.textPrimary,
        fontSize: 14,
      ),
      bodySmall: TextStyle(
        color: GorevColors.textSecondary,
        fontSize: 13,
      ),
    ),
  );
}

String initialsFor(String fullName) {
  final trimmed = fullName.trim();
  if (trimmed.isEmpty) return '?';
  if (trimmed.toLowerCase().startsWith('yazılımcı ') || trimmed.toLowerCase().startsWith('yazilimci ')) {
    final parts = trimmed.split(RegExp(r'\s+'));
    if (parts.length >= 2) {
      return 'Y${parts.last}';
    }
  }
  final parts = trimmed.split(RegExp(r'\s+'));
  if (parts.length == 1) {
    return parts.first.substring(0, parts.first.length >= 2 ? 2 : 1).toUpperCase();
  }
  return '${parts.first[0]}${parts[1][0]}'.toUpperCase();
}

Color avatarColorFor(String label) {
  final key = initialsFor(label);
  switch (key) {
    case 'MA':
      return const Color(0xFF1B3B2B);
    case 'Y1':
      return const Color(0xFF8C4A19);
    case 'Y2':
      return const Color(0xFF1D4E7A);
    case 'Y3':
      return const Color(0xFF6D2E5E);
    default:
      final palette = [
        const Color(0xFF1B3B2B),
        const Color(0xFF8C4A19),
        const Color(0xFF1D4E7A),
        const Color(0xFF6D2E5E),
        const Color(0xFF3E4E2B),
      ];
      return palette[label.hashCode.abs() % palette.length];
  }
}

String displayStatusLabel(String raw) {
  switch (raw) {
    case 'Yapilacak':
    case 'Yapılacak':
      return 'Yapılacak';
    case 'Devam Ediyor':
      return 'Devam Ediyor';
    case 'Tamamlandi':
    case 'Tamamlandı':
      return 'Tamamlandı';
    case 'Arsivlendi':
    case 'Arşivlendi':
      return 'Arşivlendi';
    case 'Olusturuldu':
    case 'Oluşturuldu':
      return 'Oluşturuldu';
    default:
      return raw;
  }
}

String apiStatusKey(String displayOrKey) {
  switch (displayOrKey) {
    case 'Yapılacak':
    case 'Yapilacak':
      return 'Yapilacak';
    case 'Devam Ediyor':
      return 'Devam Ediyor';
    case 'Tamamlandı':
    case 'Tamamlandi':
      return 'Tamamlandi';
    case 'Arşivlendi':
    case 'Arsivlendi':
      return 'Arsivlendi';
    case 'Oluşturuldu':
    case 'Olusturuldu':
      return 'Olusturuldu';
    default:
      return displayOrKey;
  }
}

String formatDateShort(DateTime? dt) {
  if (dt == null) return 'Tarih yok';
  final local = dt.toLocal();
  const months = [
    'Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz',
    'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara',
  ];
  final hh = local.hour.toString().padLeft(2, '0');
  final mm = local.minute.toString().padLeft(2, '0');
  return '${local.day} ${months[local.month - 1]}, $hh:$mm';
}
