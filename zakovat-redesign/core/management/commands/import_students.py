"""Ro'yxatdan talabalarni guruhga qo'shadi. Odatiy rejim — sinov (bazaga yozmaydi); yozish uchun --apply.

Fayl: har qatorda «Ism — telefon» (raqam ichida bo'shliq bo'lishi mumkin). Tartib raqami (1.) olib tashlanadi.
"""
import re
from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import Enrollment, Group, RegistrationRequest, Student
from core.names import normalize_username
from core.phones import phone_key
from core.phones import canonical_phone
from core.students_service import enroll, get_or_attach_student


class Command(BaseCommand):
    help = "Ro'yxatdan talabalarni guruhga qo'shish (sinov yoki --apply)"

    def add_arguments(self, p):
        p.add_argument("file")
        p.add_argument("--group", type=int, help="Guruh ID")
        p.add_argument("--from", dest="start", help="Hisob boshlanishi YYYY-MM-DD (odatda: bugun)")
        p.add_argument("--apply", action="store_true")
        p.add_argument("--davom", action="store_true", help="DIQQAT ogohlantirishlari bo'lsa ham yozish")

    def handle(self, *a, **o):
        if not o["group"]:
            for g in Group.objects.filter(is_active=True).order_by("id"):
                self.stdout.write(f"  ID {g.id}: {g.name} | {g.schedule} | {g.price}")
            raise CommandError("--group ID ni ko'rsating")
        group = Group.objects.get(pk=o["group"])
        start = date.fromisoformat(o["start"]) if o["start"] else date.today()
        rows, bad = [], []
        for line in open(o["file"], encoding="utf-8"):
            line = re.sub(r"^\s*\d+[.)]\s*", "", line.strip())
            if not line:
                continue
            line, _, own = line.partition("|")  # ixtiyoriy: «Ism — telefon | 2026-11-15»
            own = own.strip()
            line = line.strip()
            m = re.match(r"^(.+?)\s*[—–-]\s*([\d\s+()]+)$", line)
            if not m or len(re.sub(r"\D", "", m.group(2))) < 9:
                bad.append(line)
                continue
            rows.append((" ".join(m.group(1).split()), canonical_phone(m.group(2)), date.fromisoformat(own) if own else start))
        self.stdout.write(f"Guruh: {group.name} | {group.schedule} | narx {group.price} | hisob boshlanishi {start}")
        self.stdout.write(f"Qatorlar: {len(rows)} ta, o'qilmadi: {len(bad)} {bad}")
        new = old = 0
        warns = []
        with transaction.atomic():
            for name, phone, since in rows:
                st, created, err = get_or_attach_student(name, phone)
                if err:
                    raise CommandError(f"{name}: {err}")
                key = phone_key(phone)
                for other in Student.objects.exclude(pk=st.pk):
                    if key and phone_key(other.phone) == key:
                        warns.append(f"{name}: bu telefon boshqa profilga ham tegishli — «{other.full_name}» (oila a'zosi yoki bir odam ikki marta)")
                for rr in RegistrationRequest.objects.filter(status="pending"):
                    if (key and phone_key(rr.phone) == key) or normalize_username(rr.full_name) == normalize_username(name):
                        warns.append(f"{name}: botdan kutilayotgan ro'yxatdan o'tish so'rovi bor («{rr.full_name}») — avval tasdiqlang yoki rad eting")
                old_en = Enrollment.objects.filter(student=st, group=group, status="active").first()
                if old_en and old_en.billing_start_date != since:
                    warns.append(f"{name}: guruhda allaqachon bor, hisob sanasi {old_en.billing_start_date} (o'zgarmaydi, {since} emas)")
                _, changed = enroll(st, group, joined_on=since, source="import")
                new += created
                old += (not created)
                self.stdout.write(f"  {'YANGI ' if created else 'MAVJUD'} {name} {phone} {'-> yozildi, hisob ' + str(since) if changed else '(allaqachon guruhda)'}")
            for w in warns:
                self.stdout.write(self.style.WARNING("  DIQQAT " + w))
            if not o["apply"] or (warns and not o["davom"]):
                transaction.set_rollback(True)
            if o["apply"] and warns and not o["davom"]:
                raise CommandError("Ogohlantirishlar bor — hech narsa yozilmadi. Tekshiring; to'g'ri bo'lsa --davom qo'shing.")
        self.stdout.write(self.style.SUCCESS(
            f"{'YOZILDI' if o['apply'] else 'SINOV (hech narsa yozilmadi)'}: yangi {new}, mavjud profil {old}"))
