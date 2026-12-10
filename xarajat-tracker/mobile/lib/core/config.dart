/// API manzili. Ishga tushirishda o'zgartirish:
///   flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
/// Android emulyatorida `10.0.2.2` — kompyuterdagi localhost.
const apiBaseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:8000');
