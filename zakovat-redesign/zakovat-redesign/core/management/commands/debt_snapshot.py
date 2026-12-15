"""Qarzlar suratini olish va solishtirish (migratsiya va deploy xavfsizligi uchun).

    manage.py debt_snapshot --out before.csv --today 2026-11-24
    manage.py debt_snapshot --out after.csv  --today 2026-11-24
    manage.py debt_snapshot --compare before.csv after.csv
    manage.py debt_snapshot --overpayments          # to'lovi hisoblangandan ko'p yozilishlar
    manage.py debt_snapshot --duration-exceeded     # kurs davomiyligidan oshib ketgan faol yozilishlar

Buyruq v76/v77.1/v78 kodida bir xil ishlaydi (staging eski image'da ham shu faylni ishlatadi).
amount_due ma'nosi v78 da o'zgargan (jami shartnoma → bugungacha hisoblangan), shuning uchun solishtirishda
u faqat ma'lumot uchun ko'rsatiladi; asosiy nazorat — overdue_debt (muddati kelgan qarz) va to'lovlar.

Faqat O'QIYDI: bazaga hech narsa yozmaydi. --today ikkala suratda bir xil bo'lishi kerak,
aks holda farq sanadan kelib chiqadi, kod o'zgarishidan emas.
"""

import csv
import sys
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError

from core.ledger import enrollment_ledger
from core.models import Enrollment

try:  # v78+
    from core.billing.engine import account as engine_account
except ImportError:  # v76 / v77.1
    engine_account = None

FIELDS = [
    "enrollment_id", "student_id", "student", "group_id", "group", "status",
    "joined_at", "left_at", "group_price", "discount",
    "amount_due", "amount_paid", "overdue_debt", "ledger",
]
MONEY_FIELDS = ("amount_due", "amount_paid", "overdue_debt")
CHECKED_FIELDS = ("status", "joined_at", "left_at", "amount_paid", "overdue_debt")


def start_date(e):
    return getattr(e, "billing_start_date", None) or getattr(e, "joined_at", None)


def months_between(start, today):
    return (today.year - start.year) * 12 + today.month - start.month + 1


def snapshot_rows(today):
    qs = (Enrollment.objects.select_related("student", "group__course")
          .order_by("id"))
    for e in qs:
        acc = engine_account(e, today) if engine_account else None
        rows = acc.rows if acc else enrollment_ledger(e, today=today)
        overdue = sum((r["due"] - r["paid"] for r in rows if r["status"] == "debt"), Decimal("0"))
        ledger = ";".join(f"{r['month']:%Y-%m}:{r['due']}/{r['paid']}/{r['status']}" for r in rows)
        yield {
            "enrollment_id": e.id,
            "student_id": e.student_id,
            "student": e.student.full_name,
            "group_id": e.group_id,
            "group": f"{e.group.course.name} · {e.group.name}",
            "status": e.status,
            "joined_at": start_date(e).isoformat() if start_date(e) else "",
            "left_at": e.left_at.isoformat() if getattr(e, "left_at", None) else "",
            "group_price": e.group.price,
            "discount": e.discount,
            "amount_due": acc.accrued if acc else e.amount_due,
            "amount_paid": e.amount_paid,
            "overdue_debt": overdue,
            "ledger": ledger,
        }


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {row["enrollment_id"]: row for row in csv.DictReader(fh)}


def compare(before, after):
    """Qaytaradi: (o'zgarishlar ro'yxati, jami farqlar). Har bir o'zgarish = (id, talaba, maydon, oldin, keyin)."""
    changes = []
    for eid in sorted(set(before) | set(after), key=lambda x: int(x)):
        old, new = before.get(eid), after.get(eid)
        if old is None:
            changes.append((eid, new["student"], "YANGI QATOR", "", new["status"]))
            continue
        if new is None:
            changes.append((eid, old["student"], "QATOR YO'Q", old["status"], ""))
            continue
        for field in (*CHECKED_FIELDS, "ledger"):
            if old.get(field, "") != new.get(field, ""):
                changes.append((eid, new["student"], field, old.get(field, ""), new.get(field, "")))
    totals = {}
    for field in MONEY_FIELDS:
        b = sum((Decimal(r[field] or 0) for r in before.values()), Decimal("0"))
        a = sum((Decimal(r[field] or 0) for r in after.values()), Decimal("0"))
        totals[field] = (b, a)
    return changes, totals


class Command(BaseCommand):
    help = "Har bir yozilish bo'yicha qarzlar suratini CSV ga yozadi yoki ikki suratni solishtiradi (faqat o'qiydi)."

    def add_arguments(self, parser):
        parser.add_argument("--out", help="Surat yoziladigan CSV fayl")
        parser.add_argument("--today", help="Hisob sanasi YYYY-MM-DD (ikkala suratda bir xil bo'lsin)")
        parser.add_argument("--compare", nargs=2, metavar=("OLDIN", "KEYIN"), help="Ikki CSV ni solishtirish")
        parser.add_argument("--overpayments", action="store_true", help="Ortiqcha to'lovlar ro'yxati")
        parser.add_argument("--duration-exceeded", action="store_true",
                            help="Kurs davomiyligidan oshgan faol yozilishlar (muddatsiz obunada hisob davom etadi)")

    def handle(self, *args, **opts):
        if opts["compare"]:
            return self._compare(*opts["compare"])
        today = None
        if opts["today"]:
            try:
                today = date.fromisoformat(opts["today"])
            except ValueError as exc:
                raise CommandError("--today formati: YYYY-MM-DD") from exc
        if opts["overpayments"]:
            return self._overpayments(today)
        if opts["duration_exceeded"]:
            return self._duration_exceeded(today)
        if not opts["out"]:
            raise CommandError("--out, --compare, --overpayments yoki --duration-exceeded kerak.")
        if opts["out"] == "-":  # CSV stdout ga (staging: konteynerdan fayl mount qilmasdan olish uchun)
            writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            for row in snapshot_rows(today):
                writer.writerow(row)
            return
        count = 0
        with open(opts["out"], "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=FIELDS)
            writer.writeheader()
            for row in snapshot_rows(today):
                writer.writerow(row)
                count += 1
        self.stdout.write(f"{count} ta yozilish yozildi: {opts['out']}")

    def _overpayments(self, today):
        total, count = Decimal("0"), 0
        qs = Enrollment.objects.select_related("student", "group__course").order_by("student__full_name")
        for e in qs:
            if e.status == "cancelled":
                continue
            extra = engine_account(e, today).unallocated if engine_account else e.amount_paid - e.amount_due
            if extra > 0:
                count += 1
                total += extra
                self.stdout.write(f"#{e.id} | {e.student.full_name} | {e.group.course.name} · {e.group.name} | "
                                  f"holat {e.status} | ortiqcha {extra:,.0f}".replace(",", " "))
        self.stdout.write(f"Jami: {count} ta, {total:,.0f} so'm.".replace(",", " "))

    def _duration_exceeded(self, today):
        from django.utils import timezone
        today = today or timezone.localdate()
        count = 0
        qs = (Enrollment.objects.filter(status="active").select_related("student", "group__course")
              .order_by("student__full_name"))
        for e in qs:
            start = start_date(e)
            duration = max(e.group.course.duration_months or 1, 1)
            used = months_between(start, today)
            if used > duration:
                count += 1
                self.stdout.write(f"#{e.id} | {e.student.full_name} | {e.group.course.name} · {e.group.name} | "
                                  f"boshlangan {start:%d.%m.%Y} | kurs {duration} oy | hozir {used}-oy")
        self.stdout.write(f"Jami: {count} ta. Muddatsiz obunada ular «Tugatgan» qilinmasa, hisob davom etadi.")

    def _compare(self, before_path, after_path):
        before, after = read_csv(before_path), read_csv(after_path)
        changes, totals = compare(before, after)
        self.stdout.write(f"Oldin: {len(before)} ta yozilish, keyin: {len(after)} ta.")
        for field, (b, a) in totals.items():
            mark = "" if b == a else ("  (ma'nosi o'zgargan, ma'lumot uchun)" if field == "amount_due" else "  <-- FARQ")
            self.stdout.write(f"Jami {field}: {b} -> {a}{mark}")
        if not changes:
            self.stdout.write(self.style.SUCCESS("Farq yo'q."))
            return
        affected = len({c[0] for c in changes})
        self.stdout.write(self.style.WARNING(f"{affected} ta yozilishda farq bor:"))
        for eid, student, field, old, new in changes:
            self.stdout.write(f"  #{eid} {student} | {field}: {old} -> {new}")
