import 'package:intl/intl.dart';

final _int = NumberFormat('#,##0', 'en');
final _dec = NumberFormat('#,##0.00', 'en');

/// 25000 -> "25 000"
String fmtNum(double v) {
  final s = (v == v.truncateToDouble() ? _int.format(v) : _dec.format(v));
  return s.replaceAll(',', ' ');
}

/// 25000 -> "25 000 UZS"; [signed] bo'lsa +/- belgisi bilan.
String fmtMoney(double v, {String currency = 'UZS', bool signed = false}) {
  final sign = signed ? (v > 0 ? '+' : (v < 0 ? '−' : '')) : (v < 0 ? '−' : '');
  return '$sign${fmtNum(v.abs())} $currency';
}

String fmtDay(DateTime d, DateTime now) {
  final today = DateTime(now.year, now.month, now.day);
  final day = DateTime(d.year, d.month, d.day);
  final diff = today.difference(day).inDays;
  if (diff == 0) return 'Bugun';
  if (diff == 1) return 'Kecha';
  return DateFormat('dd.MM.yyyy').format(d);
}

const _months = [
  'Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun',
  'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr',
];

String monthName(DateTime m) => '${_months[m.month - 1]} ${m.year}';
String shortMonth(DateTime m) => _months[m.month - 1].substring(0, 3);
String fmtTime(DateTime d) => DateFormat('HH:mm').format(d);

/// "25 000", "25000", "25 000,5" -> double (noto'g'ri bo'lsa null).
double? parseAmount(String input) {
  final s = input.replaceAll(RegExp(r'[\s ]'), '').replaceAll(',', '.');
  return double.tryParse(s);
}

const _weekdays = ['Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba', 'Yakshanba'];

/// "10 Dekabr, Payshanba"
String fmtLongDate(DateTime d) => '${d.day} ${_months[d.month - 1]}, ${_weekdays[d.weekday - 1]}';
