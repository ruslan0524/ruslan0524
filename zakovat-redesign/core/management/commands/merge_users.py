from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import User


class Command(BaseCommand):
    help = (
        "Takroriy foydalanuvchilarni asosiy foydalanuvchiga birlashtiradi. "
        "Standart holatda faqat rejani ko'rsatadi. Bajarish uchun --apply qo'shing."
    )

    def add_arguments(self, parser):
        parser.add_argument("--keep", type=int, required=True, help="Saqlanadigan asosiy foydalanuvchi id")
        parser.add_argument("--drop", type=str, required=True, help="O'chiriladiganlar id, vergul bilan: 5,7")
        parser.add_argument("--apply", action="store_true", help="Haqiqatan bajarish")

    def handle(self, *args, **options):
        keep_id = options["keep"]
        drop_ids = sorted({int(x) for x in options["drop"].split(",") if x.strip()})

        if keep_id in drop_ids:
            raise CommandError("Asosiy id ham o'chiriladiganlar ro'yxatida bo'lib qolmasin.")

        keep = User.objects.filter(pk=keep_id).first()
        if keep is None:
            raise CommandError(f"Asosiy foydalanuvchi topilmadi: id={keep_id}")

        drops = list(User.objects.filter(pk__in=drop_ids))
        if len(drops) != len(drop_ids):
            raise CommandError("O'chiriladigan id lardan ba'zilari topilmadi.")

        # Bog'liq yozuvlar: guruh, to'lov, davomat va boshqalar
        plan = []
        for rel in User._meta.related_objects:
            if rel.many_to_many:
                continue
            count = rel.related_model.objects.filter(**{f"{rel.field.name}__in": drop_ids}).count()
            if count:
                plan.append((rel.related_model.__name__, rel.field.name, count))

        self.stdout.write(f"Asosiy: id={keep.id} {keep.username!r} rol={keep.role}")
        self.stdout.write(f"O'chiriladi: {[(u.id, u.username) for u in drops]}")
        if plan:
            self.stdout.write("Qayta biriktiriladigan yozuvlar:")
            for model_name, field_name, count in plan:
                self.stdout.write(f"  {model_name}.{field_name}: {count} ta")
        else:
            self.stdout.write("Qayta biriktiriladigan bog'liq yozuv yo'q.")

        if not options["apply"]:
            self.stdout.write(self.style.WARNING("\nHech narsa o'zgartirilmadi. Bajarish uchun --apply qo'shing."))
            return

        with transaction.atomic():
            # Telegram ID va telefon asosiy akkauntga o'tadi (agar u bo'sh bo'lsa)
            telegram_candidate = keep.telegram_id or next((u.telegram_id for u in drops if u.telegram_id), None)
            phone_candidate = keep.phone or next((u.phone for u in drops if u.phone), "")

            # Unikal telegram_id to'qnashmasligi uchun avval o'chiriladiganlardan olib tashlaymiz
            User.objects.filter(pk__in=drop_ids).update(telegram_id=None)

            keep.telegram_id = telegram_candidate
            keep.phone = phone_candidate
            keep.save()

            for rel in User._meta.related_objects:
                if rel.many_to_many:
                    continue
                rel.related_model.objects.filter(**{f"{rel.field.name}__in": drop_ids}).update(
                    **{rel.field.name: keep}
                )

            User.objects.filter(pk__in=drop_ids).delete()

        self.stdout.write(self.style.SUCCESS(f"Tayyor. id={keep.id} asosiy qoldi, {len(drops)} ta takror o'chirildi."))
