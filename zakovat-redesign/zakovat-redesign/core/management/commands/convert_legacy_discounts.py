"""v78 dan oldingi «jami chegirma»larni ko'rsatish va (tasdiqlangan id lar uchun) oylik hisobga o'tkazish.

v77.1 da jami chegirma faqat «kerak summa»dan ayrilgan, oylik qarzdan esa ayrilmagan — shuning uchun bunday
o'quvchilarda «soxta qarz» ko'rinadi. Tarix qayta hisoblanmaydi: chegirma kurs oylariga teng bo'linadi,
o'tgan va joriy oylar uchun — kamaytiruvchi tuzatish (FinancialAdjustment), kelgusi oylar uchun — oylik chegirma.

    manage.py convert_legacy_discounts                       # ro'yxat va reja (bazaga yozmaydi)
    manage.py convert_legacy_discounts --apply --ids 12,15   # faqat tasdiqlangan yozilishlar
"""

from decimal import ROUND_FLOOR, Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.ledger import add_months, month_label, month_start
from core.models import AuditLog, Enrollment, EnrollmentDiscount, FinancialAdjustment

REASON = "v78: eski jami chegirma ko'chirildi"


def plan(enrollment, today):
    """[(oy, summa, 'adjustment' | 'discount')] — chegirma kurs oylariga bo'lingan."""
    duration = max(enrollment.group.course.duration_months or 1, 1)
    total = Decimal(enrollment.discount).quantize(Decimal("1"))
    share = (total / duration).quantize(Decimal("1"), rounding=ROUND_FLOOR)
    amounts = [share] * duration
    amounts[0] += total - share * duration
    start = month_start(enrollment.billing_start_date)
    current = month_start(today)
    out = []
    for i, amount in enumerate(amounts):
        month = add_months(start, i)
        if amount > 0:
            out.append((month, amount, "adjustment" if month <= current else "discount"))
    return out


class Command(BaseCommand):
    help = "Eski jami chegirmalar: ro'yxat/reja (standart) yoki tasdiqlangan id lar uchun ko'chirish."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--ids", default="", help="Vergul bilan: faqat shu yozilishlar (--apply bilan majburiy)")

    def handle(self, *args, **opts):
        today = timezone.localdate()
        ids = {int(x) for x in opts["ids"].split(",") if x.strip().isdigit()}
        if opts["apply"] and not ids:
            raise CommandError("--apply faqat --ids bilan (har bir yozilish alohida tasdiqlanadi).")
        done = set(AuditLog.objects.filter(action=AuditLog.Action.LEGACY_DISCOUNT, enrollment__isnull=False)
                   .values_list("enrollment_id", flat=True))
        qs = (Enrollment.objects.filter(discount__gt=0).exclude(status=Enrollment.Status.CANCELLED)
              .select_related("student", "group__course").order_by("student__full_name"))
        if ids:
            qs = qs.filter(id__in=ids)
        count = 0
        for e in qs:
            count += 1
            steps = plan(e, today)
            mark = " [ko'chirilgan]" if e.id in done else ""
            self.stdout.write(f"#{e.id} | {e.student.full_name} | {e.group.course.name} · {e.group.name} | "
                              f"jami chegirma {e.discount:,.0f} | qarz hozir {e.debt:,.0f}{mark}".replace(",", " "))
            for month, amount, kind in steps:
                label = "tuzatish −" if kind == "adjustment" else "oylik chegirma "
                self.stdout.write(f"     {month_label(month)}: {label}{amount:,.0f}".replace(",", " "))
            if opts["apply"] and e.id not in done:
                self._apply(e, steps)
                self.stdout.write(self.style.SUCCESS(f"     ko'chirildi; yangi qarz {e.debt:,.0f}".replace(",", " ")))
        if not count:
            self.stdout.write("Eski jami chegirmali yozilish yo'q.")
        elif not opts["apply"]:
            self.stdout.write(self.style.WARNING(f"Jami {count} ta. Hech narsa o'zgartirilmadi."))

    @transaction.atomic
    def _apply(self, e, steps):
        future = [(m, a) for m, a, kind in steps if kind == "discount"]
        for month, amount, kind in steps:
            if kind == "adjustment":
                FinancialAdjustment.objects.create(enrollment=e, month=month, amount=-amount, reason=REASON)
        # kelgusi oylar: bir xil summali ketma-ket oylar bitta chegirma yozuviga birlashtiriladi
        while future:
            month, amount = future[0]
            run = [future[0]]
            for nxt in future[1:]:
                if nxt[1] == amount and nxt[0] == add_months(run[-1][0], 1):
                    run.append(nxt)
                else:
                    break
            EnrollmentDiscount.objects.create(enrollment=e, kind=EnrollmentDiscount.Kind.FIXED, value=amount,
                                              recurring=True, start_month=run[0][0], end_month=run[-1][0],
                                              reason=REASON)
            future = future[len(run):]
        AuditLog.objects.create(action=AuditLog.Action.LEGACY_DISCOUNT, student_id=e.student_id, enrollment=e,
                                reason=f"{REASON}: {e.discount:,.0f}".replace(",", " "))
