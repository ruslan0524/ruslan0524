import 'package:flutter_test/flutter_test.dart';
import 'package:xarajat_tracker/core/config.dart';

void main() {
  test('server manzilini tozalash', () {
    expect(normalizeServerUrl('192.168.1.10:8000'), 'http://192.168.1.10:8000');
    expect(normalizeServerUrl('  http://192.168.1.10:8000/  '), 'http://192.168.1.10:8000');
    expect(normalizeServerUrl('https://api.example.uz'), 'https://api.example.uz');
    expect(normalizeServerUrl('localhost:8000'), 'http://localhost:8000');
  });

  test('yaroqsiz manzillar rad etiladi', () {
    expect(normalizeServerUrl(''), isNull);
    expect(normalizeServerUrl('   '), isNull);
    expect(normalizeServerUrl('http://'), isNull);
    expect(normalizeServerUrl('ftp://host'), isNull);
  });
}
