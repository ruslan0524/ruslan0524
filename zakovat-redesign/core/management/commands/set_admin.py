from django.core.management.base import BaseCommand, CommandError

from core.models import User


class Command(BaseCommand):
    help = "Foydalanuvchini admin (yoki moliya) qiladi va telefon raqamini belgilaydi."

    def add_arguments(self, parser):
        parser.add_argument("username", help="Login (masalan: ruslan_zakovat)")
        parser.add_argument("phone", help="Telefon raqami (masalan: +998901234567)")
        parser.add_argument("--reset-telegram", action="store_true", help="Telegram bog'lanishini tozalash (qayta /start qilish uchun)")
        parser.add_argument("--finance", action="store_true", help="Admin emas, moliya xodimi qilish")

    def handle(self, *args, **options):
        try:
            user = User.objects.get(username=options["username"])
        except User.DoesNotExist:
            raise CommandError(f"Foydalanuvchi topilmadi: {options['username']}")

        user.role = User.Role.FINANCE if options["finance"] else User.Role.ADMIN
        user.phone = options["phone"].strip()
        if options["reset_telegram"]:
            user.telegram_id = None
        user.save()
        self.stdout.write(self.style.SUCCESS(
            f"{user.username}: rol={user.role}, telefon={user.phone}. "
            "Endi botda /start → Admin → telefon raqamini yuboring."
        ))
