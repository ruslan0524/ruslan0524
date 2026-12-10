/// API manzili. Ishga tushirishda o'zgartirish:
///   flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
/// Android emulyatorida `10.0.2.2` — kompyuterdagi localhost.
const apiBaseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:8000');

/// Foydalanuvchi kiritgan manzilni tozalaydi:
/// "192.168.1.10:8000" -> "http://192.168.1.10:8000", oxiridagi "/" olib tashlanadi.
/// Bo'sh yoki yaroqsiz bo'lsa `null`.
String? normalizeServerUrl(String raw) {
  var s = raw.trim();
  if (s.isEmpty) return null;
  if (!s.contains('://')) s = 'http://$s';
  while (s.endsWith('/')) {
    s = s.substring(0, s.length - 1);
  }
  final uri = Uri.tryParse(s);
  if (uri == null || !uri.hasAuthority || uri.host.isEmpty || !(uri.scheme == 'http' || uri.scheme == 'https')) {
    return null;
  }
  return s;
}
