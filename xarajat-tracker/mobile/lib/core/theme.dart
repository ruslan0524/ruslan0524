import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

/// Brend palitrasi: chuqur qora fon + zumrad (emerald).
const brandEmerald = Color(0xFF10B981);
const heroGradient = [Color(0xFF16C79A), Color(0xFF047857)];

/// Raqamlar ustun bo'lib tekis turishi uchun (tabular figures).
const tabular = [FontFeature.tabularFigures()];

ThemeData buildTheme(Brightness brightness) {
  final dark = brightness == Brightness.dark;

  final scheme = ColorScheme.fromSeed(seedColor: brandEmerald, brightness: brightness).copyWith(
    primary: dark ? const Color(0xFF34D399) : const Color(0xFF059669),
    onPrimary: dark ? const Color(0xFF04281D) : Colors.white,
    primaryContainer: dark ? const Color(0xFF0F3D31) : const Color(0xFFD1FAE5),
    onPrimaryContainer: dark ? const Color(0xFFA7F3D0) : const Color(0xFF064E3B),
    surface: dark ? const Color(0xFF0B0F14) : const Color(0xFFF4F7F6),
    onSurface: dark ? const Color(0xFFE8EEF4) : const Color(0xFF0F1720),
    onSurfaceVariant: dark ? const Color(0xFF93A1B3) : const Color(0xFF5B6B7A),
    surfaceContainerLowest: dark ? const Color(0xFF080B0F) : Colors.white,
    surfaceContainerLow: dark ? const Color(0xFF10161F) : Colors.white,
    surfaceContainer: dark ? const Color(0xFF141C27) : Colors.white,
    surfaceContainerHigh: dark ? const Color(0xFF1B2533) : const Color(0xFFECF1EF),
    surfaceContainerHighest: dark ? const Color(0xFF223044) : const Color(0xFFE2E9E6),
    outlineVariant: dark ? const Color(0xFF243044) : const Color(0xFFDDE5E1),
    error: const Color(0xFFF43F5E),
  );

  final base = ThemeData(brightness: brightness, colorScheme: scheme, useMaterial3: true);
  final t = base.textTheme;
  final textTheme = t.copyWith(
    headlineLarge: t.headlineLarge?.copyWith(fontWeight: FontWeight.w800, letterSpacing: -1),
    headlineMedium: t.headlineMedium?.copyWith(fontWeight: FontWeight.w800, letterSpacing: -0.8),
    headlineSmall: t.headlineSmall?.copyWith(fontWeight: FontWeight.w700, letterSpacing: -0.4),
    titleLarge: t.titleLarge?.copyWith(fontWeight: FontWeight.w700, letterSpacing: -0.3),
    titleMedium: t.titleMedium?.copyWith(fontWeight: FontWeight.w700),
    titleSmall: t.titleSmall?.copyWith(fontWeight: FontWeight.w600),
    labelLarge: t.labelLarge?.copyWith(fontWeight: FontWeight.w600),
    labelMedium: t.labelMedium?.copyWith(fontWeight: FontWeight.w600, letterSpacing: 0.2),
  );

  final radius = BorderRadius.circular(14);

  return base.copyWith(
    scaffoldBackgroundColor: scheme.surface,
    textTheme: textTheme,
    appBarTheme: AppBarTheme(
      backgroundColor: scheme.surface,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: textTheme.titleLarge?.copyWith(color: scheme.onSurface),
      systemOverlayStyle: dark ? SystemUiOverlayStyle.light : SystemUiOverlayStyle.dark,
    ),
    cardTheme: CardThemeData(
      color: scheme.surfaceContainer,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: BorderSide(color: scheme.outlineVariant.withValues(alpha: dark ? 0.7 : 1)),
      ),
    ),
    navigationBarTheme: NavigationBarThemeData(
      height: 68,
      backgroundColor: scheme.surfaceContainerLow,
      surfaceTintColor: Colors.transparent,
      indicatorColor: scheme.primary.withValues(alpha: 0.16),
      labelTextStyle: WidgetStatePropertyAll(textTheme.labelMedium),
    ),
    floatingActionButtonTheme: FloatingActionButtonThemeData(
      backgroundColor: scheme.primary,
      foregroundColor: scheme.onPrimary,
      elevation: 3,
      highlightElevation: 6,
      extendedTextStyle: textTheme.labelLarge?.copyWith(fontWeight: FontWeight.w700),
      shape: const StadiumBorder(),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size.fromHeight(52),
        shape: RoundedRectangleBorder(borderRadius: radius),
        textStyle: textTheme.labelLarge?.copyWith(fontSize: 16),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: scheme.surfaceContainerHigh,
      border: OutlineInputBorder(borderRadius: radius, borderSide: BorderSide.none),
      enabledBorder: OutlineInputBorder(borderRadius: radius, borderSide: BorderSide.none),
      focusedBorder: OutlineInputBorder(borderRadius: radius, borderSide: BorderSide(color: scheme.primary, width: 1.5)),
    ),
    chipTheme: ChipThemeData(
      shape: const StadiumBorder(),
      side: BorderSide(color: scheme.outlineVariant),
      backgroundColor: scheme.surfaceContainer,
      selectedColor: scheme.primary.withValues(alpha: 0.18),
      labelStyle: textTheme.labelLarge,
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      shape: RoundedRectangleBorder(borderRadius: radius),
    ),
    dividerTheme: DividerThemeData(color: scheme.outlineVariant, space: 1, thickness: 1),
  );
}
