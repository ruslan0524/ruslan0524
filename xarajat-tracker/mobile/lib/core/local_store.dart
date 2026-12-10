import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/models.dart';

/// Lokal kesh: oxirgi sinxronlangan holat + yuborilmagan o'zgarishlar.
class LocalStore {
  LocalStore(this._prefs);
  final SharedPreferences _prefs;
  static const _key = 'app_data_v1';

  AppData load() {
    final raw = _prefs.getString(_key);
    if (raw == null) return AppData.empty;
    try {
      return AppData.fromJson(jsonDecode(raw) as Map<String, dynamic>);
    } catch (_) {
      return AppData.empty; // buzilgan kesh — serverdan qayta olinadi
    }
  }

  Future<void> save(AppData d) => _prefs.setString(_key, jsonEncode(d.toJson()));
  Future<void> clear() => _prefs.remove(_key);
}
