from collections import defaultdict

from django.core.management.base import BaseCommand

from core.models import User
from core.names import normalize_username


def phone_key(phone: str) -> str:
    digits = "".join(ch for ch in (phone or "") if ch.isdigit())
    return digits[-9:] if digits else ""


def name_order_key(username: str) -> str:
    """'Maxmudov Ruslan' va 'Ruslan Maxmudov' bir xil kalit beradi."""
    return " ".join(sorted(normalize_username(username).split()))


class Command(BaseCommand):
    help = "Takrorlangan foydalanuvchilarni topadi (hech narsani o'zgartirmaydi)."

    def handle(self, *args, **options):
        by_name = defaultdict(list)
        by_order = defaultdict(list)
        by_phone = defaultdict(list)

        for u in User.objects.all().order_by("id"):
            by_name[normalize_username(u.username)].append(u)
            by_order[name_order_key(u.username)].append(u)
            key = phone_key(u.phone)
            if key:
                by_phone[key].append(u)

        found = False
        sections = (
            ("Bir xil ism", by_name),
            ("Ism o'rni almashgan", by_order),
            ("Bir xil telefon", by_phone),
        )
        for title, groups in sections:
            for key, users in groups.items():
                if len(users) < 2:
                    continue
                found = True
                self.stdout.write(f"\n{title}: {key}")
                for u in users:
                    self.stdout.write(
                        f"  id={u.id}  ism={u.username!r}  rol={u.role}  "
                        f"tel={u.phone or '-'}  telegram={u.telegram_id or '-'}  faol={u.is_active}"
                    )

        if not found:
            self.stdout.write("Takrorlangan foydalanuvchi topilmadi.")
        else:
            self.stdout.write(
                "\nBirlashtirish uchun: python manage.py merge_users --keep ASOSIY_ID --drop ID1,ID2"
                "\nAvval faqat ko'rsatadi, --apply bergandagina o'zgartiradi."
            )
