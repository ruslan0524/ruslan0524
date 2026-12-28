from datetime import datetime, time
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models, transaction
from django.db.models import Sum
from django.utils import timezone

from .names import normalize_username


username_validator = RegexValidator("^[\\w .@+'ʻʼ-]+$", "Foydalanuvchi nomida faqat harf, raqam, bo'shliq va @ . + - _ ' belgilari bo'lishi mumkin.")

class User(AbstractUser):
    """Tizim foydalanuvchisi: admin, o'qituvchi, moliya xodimi."""
    username = models.CharField(
        "Foydalanuvchi nomi",
        max_length=150,
        unique=True,
        help_text='Ism va familiya yoki login. Masalan: Maxmudov Ruslan',
        validators=[username_validator],
        error_messages={"unique": 'Bunday foydalanuvchi nomi allaqachon mavjud.'},
    )
    subject = models.ForeignKey(
        "Course", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="teachers", verbose_name="Fani",
    )


    def clean(self):
        super().clean()
        key = normalize_username(self.username)
        clash = [
            u for u in User.objects.exclude(pk=self.pk)
            if normalize_username(u.username) == key
        ]
        if clash:
            raise ValidationError({"username": "Bunday ism (katta-kichik harf va bo'shliqlarni hisobga olmasdan) allaqachon mavjud."})

        digits = "".join(ch for ch in (self.phone or "") if ch.isdigit())[-9:]
        if digits:
            phone_clash = [
                u for u in User.objects.exclude(pk=self.pk).exclude(phone="")
                if "".join(ch for ch in u.phone if ch.isdigit())[-9:] == digits
            ]
            if phone_clash:
                raise ValidationError({"phone": "Bu telefon raqami boshqa foydalanuvchiga biriktirilgan."})

    def save(self, *args, **kwargs):
        # createsuperuser orqali yaratilgan akkaunt avtomatik admin bo'ladi
        if self.is_superuser and self.role == self.Role.TEACHER:
            self.role = self.Role.ADMIN
        if self.role == self.Role.ADMIN:
            self.is_staff = True  # admin paneliga kirish uchun
        elif self.role == self.Role.FINANCE and not self.is_superuser:
            self.is_staff = False  # moliya xodimi Django admin'iga kirmaydi (v107): panel orqali ishlaydi
        super().save(*args, **kwargs)

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        TEACHER = "teacher", "O'qituvchi"
        FINANCE = "finance", "Moliya xodimi"

    role = models.CharField("Rol", max_length=20, choices=Role.choices, default=Role.TEACHER)
    phone = models.CharField("Telefon", max_length=20, blank=True)
    telegram_id = models.BigIntegerField("Telegram ID", null=True, blank=True, unique=True)

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"


def clean_reason(reason: str, message: str) -> str:
    reason = " ".join((reason or "").split())
    if len(reason) < 3:
        raise ValidationError(message)
    return reason[:200]


class Student(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.PROTECT, null=True, blank=True, verbose_name="Tashkilot")
    class Status(models.TextChoices):
        ACTIVE = "active", "Faol"
        PAUSED = "paused", "To'xtatilgan"
        LEFT = "left", "Chiqib ketgan"

    full_name = models.CharField("F.I.Sh.", max_length=150)
    phone = models.CharField("Telefon", max_length=20)
    parent_phone = models.CharField("Ota-ona telefoni", max_length=20, blank=True)
    birth_date = models.DateField("Tug'ilgan sana", null=True, blank=True)
    telegram_id = models.BigIntegerField("Talaba Telegram ID", null=True, blank=True, unique=True)
    parent_telegram_id = models.BigIntegerField("Ota-ona Telegram ID", null=True, blank=True, db_index=True)
    status = models.CharField("Holat", max_length=20, choices=Status.choices, default=Status.ACTIVE)
    note = models.TextField("Izoh", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    archived_at = models.DateTimeField("Arxivlangan vaqt", null=True, blank=True)
    archived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="archived_students", verbose_name="Arxivlagan xodim",
    )
    archive_reason = models.CharField("Arxivlash sababi", max_length=200, blank=True)

    class Meta:
        verbose_name = "Talaba"
        verbose_name_plural = "Talabalar"
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name

    @property
    def is_archived(self) -> bool:
        return self.archived_at is not None

    @property
    def debt(self) -> Decimal:
        """Barcha yozilishlar bo'yicha qarz (faqat musbat balanslar)."""
        from .billing.engine import accounts
        return sum((a.debt for a in accounts(self.enrollments.all()).values()), Decimal("0"))

    def archive(self, user, reason: str):
        """Talabani arxivga o'tkazadi: holati «Chiqib ketgan», faol yozilishlari yopiladi.

        Hech narsa o'chirilmaydi: to'lovlar va davomat tarixi saqlanadi, qaytarish mumkin.
        """
        reason = clean_reason(reason, "Arxivlash sababini yozing.")
        with transaction.atomic():
            changed = Student.objects.filter(pk=self.pk, archived_at__isnull=True).update(
                status=self.Status.LEFT, archived_at=timezone.now(), archived_by=user, archive_reason=reason,
            )
            if not changed:
                raise ValidationError("Talaba allaqachon arxivda.")
            self.enrollments.filter(status=Enrollment.Status.ACTIVE).update(
                status=Enrollment.Status.LEFT, left_by_archive=True, left_at=timezone.localdate(),
            )
            AuditLog.objects.create(user=user, action=AuditLog.Action.STUDENT_ARCHIVE, student=self, reason=reason)
        self.refresh_from_db()

    def restore(self, user):
        """Arxivdan qaytaradi: arxivlash paytida yopilgan yozilishlar qayta ochiladi."""
        with transaction.atomic():
            changed = Student.objects.filter(pk=self.pk, archived_at__isnull=False).update(
                status=self.Status.ACTIVE, archived_at=None, archived_by=None, archive_reason="",
            )
            if not changed:
                raise ValidationError("Talaba arxivda emas.")
            self.enrollments.filter(left_by_archive=True).update(
                status=Enrollment.Status.ACTIVE, left_by_archive=False, left_at=None,
            )
            AuditLog.objects.create(user=user, action=AuditLog.Action.STUDENT_RESTORE, student=self)
        self.refresh_from_db()


class Course(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.PROTECT, null=True, blank=True, verbose_name="Tashkilot")
    """Fan (masalan, Matematika, Ingliz tili). Guruhlar shu fanga tegishli bo'ladi."""

    name = models.CharField("Fan nomi", max_length=150)
    description = models.TextField("Tavsif", blank=True)
    price = models.DecimalField(
        "Narxi (so'm) — eskirgan", max_digits=12, decimal_places=2, default=0, blank=True,
        help_text="Endi hisobga olinmaydi. Pul summasi guruh narxidan hisoblanadi.",
    )
    duration_months = models.PositiveSmallIntegerField("Davomiyligi (oy)", default=3)
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        verbose_name = "Fan"
        verbose_name_plural = "Fanlar"

    def __str__(self):
        return self.name


class Group(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.PROTECT, null=True, blank=True, verbose_name="Tashkilot")
    branch = models.ForeignKey("core.Branch", on_delete=models.PROTECT, null=True, blank=True, verbose_name="Filial")
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="groups", verbose_name="Kurs")
    name = models.CharField("Guruh nomi", max_length=100)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="teaching_groups",
        limit_choices_to={"role__in": ["teacher", "admin"]},
        verbose_name="O'qituvchi",
    )
    schedule = models.CharField("Dars jadvali", max_length=100, help_text="Masalan: Du-Chor-Juma 18:00")
    lesson_minutes = models.PositiveSmallIntegerField("Dars davomiyligi (daqiqa)", default=90, db_default=90)
    room = models.CharField("Xona", max_length=40, blank=True, default="", db_default="")
    price = models.DecimalField(
        "Guruh narxi (so'm / oy)", max_digits=12, decimal_places=2, default=0,
        help_text="Har oy uchun to'lov. O'quvchi guruhga qo'shilganda oylik qarz shu narx bo'ladi.",
    )
    start_date = models.DateField("Boshlanish sanasi")
    end_date = models.DateField("Tugash sanasi", null=True, blank=True)
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        verbose_name = "Guruh"
        verbose_name_plural = "Guruhlar"

    def clean(self):
        from .tenancy import check_group_tenancy
        super().clean()
        check_group_tenancy(self)

    def save(self, *args, **kwargs):
        from .tenancy import check_group_tenancy
        check_group_tenancy(self)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.course.name} — {self.name}"


def first_of_current_month():
    """Sana kiritilmagan yozilish: joriy oy boshidan (to'liq oy hisoblanadi)."""
    return timezone.localdate().replace(day=1)


class Enrollment(models.Model):
    """Talabaning guruhga yozilishi. Moliyaviy holat shu yerda hisoblanadi."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Faol"
        COMPLETED = "completed", "Tugatgan"
        LEFT = "left", "Chiqib ketgan"
        CANCELLED = "cancelled", "Bekor qilingan (xato qo'shilgan)"

    class Source(models.TextChoices):
        IMPORT = "import", "Ommaviy import"
        PANEL = "panel", "Veb panel"
        REGISTRATION = "registration", "Bot: ro'yxatdan o'tish (tasdiqlangan)"
        BOT = "bot", "Bot"
        ADMIN = "admin", "Admin panel"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="enrollments", verbose_name="Talaba")
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="enrollments", verbose_name="Guruh")
    # Bazadagi ustun nomi «joined_at» bo'lib qoladi (v77.1 kodi bilan moslik, tez rollback uchun).
    billing_start_date = models.DateField(
        "Hisob boshlanish sanasi", db_column="joined_at", default=first_of_current_month,
        help_text="Moliyaviy hisob shu kundan boshlanadi. Ommaviy importda — oyning 1-kuni, "
                  "keyin qo'shilganlarda — haqiqiy qo'shilgan kun.",
    )
    entered_at = models.DateTimeField("Platformaga kiritilgan", null=True, blank=True, editable=False,
                                      help_text="Bo'sh = noma'lum (v78 dan oldin kiritilgan).")
    source = models.CharField("Qo'shilgan kanal", max_length=20, choices=Source.choices, blank=True,
                              default="", db_default="", editable=False)
    first_month_lessons_total = models.PositiveSmallIntegerField(
        "Birinchi oydagi darslar", null=True, blank=True, editable=False)
    first_month_lessons_billed = models.PositiveSmallIntegerField(
        "Birinchi oyda to'lanadigan darslar", null=True, blank=True, editable=False)
    left_at = models.DateField("Chiqqan sana", null=True, blank=True,
                               help_text="Guruhdan chiqqan kun. Chiqqan oy to'liq hisoblanadi, keyingi oylar hisoblanmaydi.")
    status = models.CharField("Holat", max_length=20, choices=Status.choices, default=Status.ACTIVE)
    # v78 dan oldingi «jami chegirma». Yangi chegirmalar EnrollmentDiscount da; bu qiymat faqat tarix uchun
    # saqlanadi va oylik hisobda ishlatilmaydi (ko'chirish — convert_legacy_discounts, tasdiq bilan).
    discount = models.DecimalField("Eski chegirma (jami, v78 gacha)", max_digits=12, decimal_places=2,
                                   default=Decimal("0"))
    left_by_archive = models.BooleanField("Talaba arxivlanganda yopilgan", default=False, editable=False)

    class LeftReason(models.TextChoices):
        MOVED_GROUP = "moved_group", "Boshqa guruhga ko'chirildi"
        FINISHED = "finished", "Kursni tugatdi"
        MOVED_AWAY = "moved_away", "Ko'chib ketdi"
        PRICE = "price", "Narx to'g'ri kelmadi"
        SCHEDULE = "schedule", "Dars vaqti mos kelmadi"
        OTHER_CENTER = "other_center", "Boshqa markazga ketdi"
        QUALITY = "quality", "Dars sifatidan norozi"
        NO_CONTACT = "no_contact", "Aloqa yo'q / sabab noma'lum"
        OTHER = "other", "Boshqa sabab"

    left_reason = models.CharField("Chiqish sababi", max_length=20, choices=LeftReason.choices, blank=True,
                                   default="", db_default="")
    # Xato qo'shilgan yozilish o'chirilmaydi, bekor qilinadi: davomat va test natijalari saqlanadi.
    cancelled_at = models.DateTimeField("Bekor qilingan vaqt", null=True, blank=True, editable=False)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, editable=False,
        related_name="+", verbose_name="Kim bekor qildi",
    )
    cancel_reason = models.CharField("Bekor qilish sababi", max_length=200, blank=True, editable=False)

    class Meta:
        verbose_name = "Yozilish"
        verbose_name_plural = "Yozilishlar"
        constraints = [
            models.UniqueConstraint(fields=["student", "group"], name="unique_student_group"),
        ]

    def __str__(self):
        return f"{self.student} → {self.group}"

    def clean(self):
        super().clean()
        if self.status in (self.Status.LEFT, self.Status.COMPLETED) and not self.left_at:
            raise ValidationError({"left_at": "«Chiqib ketgan» yoki «Tugatgan» uchun chiqish sanasi majburiy "
                                              "(shu oy to'liq hisoblanadi, keyingi oylar hisoblanmaydi)."})

    def save(self, *args, **kwargs):
        adding = self._state.adding
        if adding:
            if self.entered_at is None:
                self.entered_at = timezone.now()
            if self.first_month_lessons_total is None and self.billing_start_date:
                from .billing.schedule import first_month_lessons
                self.first_month_lessons_total, self.first_month_lessons_billed = first_month_lessons(
                    self.group, self.billing_start_date)
        super().save(*args, **kwargs)
        if adding:
            from .billing.services import ensure_initial_price
            ensure_initial_price(self)

    # Moliyaviy ko'rsatkichlar — yagona hisob dvigatelidan (core.billing). Muddatsiz obunada «jami shartnoma»
    # tushunchasi yo'q: amount_due = bugungacha hisoblangan summa (o'tgan va joriy oylar + tuzatishlar).
    @property
    def account(self):
        """Hisob. Ro'yxatlarda engine.attach_accounts oldindan biriktiradi (so'rovsiz), aks holda har safar yangidan."""
        acc = self.__dict__.get("_account")
        if acc is None:
            from .billing.engine import account
            acc = account(self)
        return acc

    def refresh_from_db(self, *args, **kwargs):
        self.__dict__.pop("_account", None)
        return super().refresh_from_db(*args, **kwargs)

    @property
    def amount_due(self) -> Decimal:
        return self.account.accrued

    @property
    def amount_paid(self) -> Decimal:
        return self.account.paid_total

    @property
    def balance(self) -> Decimal:
        """Musbat qiymat — qarz (bugungacha), manfiy — ortiqcha to'lov."""
        return self.amount_due - self.amount_paid

    @property
    def debt(self) -> Decimal:
        """Muddati kelgan to'lanmagan summa (o'tgan va joriy oylar). Manfiy emas."""
        return self.account.debt

    @property
    def is_cancelled(self) -> bool:
        return self.status == self.Status.CANCELLED

    def cancel(self, user, reason: str):
        """Xato qo'shilgan yozilishni bekor qiladi. Hech narsa o'chirilmaydi.

        Davomat va test natijalari bazada qoladi; yozilish ro'yxatlar, qarz va hisobotlardan chiqadi.
        Bekor qilinmagan to'lovi bo'lsa, rad etiladi: avval to'lov bekor qilinishi kerak.
        """
        reason = clean_reason(reason, "Bekor qilish sababini yozing (kamida 3 harf).")
        with transaction.atomic():
            locked = Enrollment.objects.select_for_update().get(pk=self.pk)
            if locked.status == self.Status.CANCELLED:
                raise ValidationError("Bu yozilish allaqachon bekor qilingan.")
            if locked.payments.valid().exists():
                raise ValidationError("Bu yozilishda to'lov bor. Avval to'lovni bekor qiling, so'ng yozilishni bekor qiling.")
            Enrollment.objects.filter(pk=self.pk).update(
                status=self.Status.CANCELLED, cancelled_at=timezone.now(), cancelled_by=user, cancel_reason=reason,
            )
            AuditLog.objects.create(
                user=user, action=AuditLog.Action.ENROLLMENT_CANCEL, student_id=locked.student_id,
                reason=f"{locked.group}: {reason}"[:200],
            )
        self.refresh_from_db()


class Lesson(models.Model):
    class Status(models.TextChoices):
        HELD = "held", "Dars (o'tkaziladi / o'tkazildi)"
        CANCELLED = "cancelled", "Bekor qilindi (boshqa kunga ko'chirildi)"

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="lessons", verbose_name="Guruh")
    date = models.DateField("Sana")
    topic = models.CharField("Mavzu", max_length=200, blank=True)
    attendance_submitted_at = models.DateTimeField("Davomat yuborilgan", null=True, blank=True)
    # Bekor qilingan dars o'chirilmaydi: holati o'zgaradi va o'rniga o'tiladigan dars unga bog'lanadi.
    status = models.CharField("Holat", max_length=12, choices=Status.choices, default=Status.HELD,
                              db_default=Status.HELD)
    cancel_reason = models.CharField("Bekor qilish sababi", max_length=200, blank=True, default="", db_default="")
    cancelled_at = models.DateTimeField("Bekor qilingan vaqt", null=True, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="+", verbose_name="Kim bekor qildi")
    makeup_for = models.OneToOneField("self", on_delete=models.PROTECT, null=True, blank=True,
                                      related_name="makeup", verbose_name="Qaysi dars o'rniga")
    billing_month = models.DateField("Asl rejalashtirilgan oy", null=True, blank=True,
                                     help_text="O'rniga o'tiladigan dars asl darsning oyiga tegishli.")

    class Meta:
        verbose_name = "Dars"
        verbose_name_plural = "Darslar"
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["group", "date"], name="unique_lesson_per_day"),
        ]

    def __str__(self):
        return f"{self.group} — {self.date}"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Keldi"
        ABSENT = "absent", "Kelmadi"
        LATE = "late", "Kechikdi"
        EXCUSED = "excused", "Sababli"

    class AbsenceReason(models.TextChoices):
        SICK = "sick", "Kasal"
        FAMILY = "family", "Oilaviy"
        OTHER = "other", "Boshqa"

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="attendances", verbose_name="Dars")
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="attendances", verbose_name="Yozilish")
    status = models.CharField("Holat", max_length=20, choices=Status.choices, default=Status.PRESENT)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="marked_attendances",
        verbose_name="Belgilagan",
    )
    marked_at = models.DateTimeField("Belgilangan vaqt", auto_now=True)
    note = models.CharField("Sabab", max_length=200, blank=True)
    absence_reason = models.CharField(
        "Kelmaslik sababi (ota-ona)", max_length=20, blank=True, choices=AbsenceReason.choices,
    )
    absence_reason_text = models.CharField("Sabab matni", max_length=200, blank=True)
    absence_reason_at = models.DateTimeField("Sabab yuborilgan", null=True, blank=True)
    parent_notified_at = models.DateTimeField("Ota-onaga xabar yuborilgan", null=True, blank=True)

    class Meta:
        verbose_name = "Davomat"
        verbose_name_plural = "Davomat"
        constraints = [
            models.UniqueConstraint(fields=["lesson", "enrollment"], name="unique_attendance_per_lesson"),
        ]

    def __str__(self):
        return f"{self.enrollment.student} — {self.lesson.date}: {self.get_status_display()}"


class PaymentQuerySet(models.QuerySet):
    def valid(self):
        """Bekor qilinmagan to'lovlar: barcha summa va hisobotlar faqat shulardan hisoblanadi."""
        return self.filter(cancelled_at__isnull=True)


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Naqd pul"
        CARD = "card", "Plastik karta"
        TRANSFER = "transfer", "Click/Payme o'tkazma"

    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="payments", verbose_name="Yozilish")
    amount = models.DecimalField("Summa (so'm)", max_digits=12, decimal_places=2)
    method = models.CharField("To'lov usuli", max_length=20, choices=Method.choices, default=Method.CASH)
    # paid_at — pul haqiqatda qachon to'langani (xodim tanlaydi, standart — hozir); entered_at — tizimga qachon kiritilgani.
    # Kassa nazorati va tushum hisobotlari paid_at bo'yicha: o'tgan kunlar pullari bugun kiritilsa ham bugungi kassaga qo'shilmaydi.
    paid_at = models.DateTimeField("To'langan vaqt", default=timezone.now)
    entered_at = models.DateTimeField("Tizimga kiritilgan vaqt", default=timezone.now, editable=False)
    for_month = models.DateField("Qaysi oy uchun", null=True, blank=True, db_index=True,
                                 help_text="Oyning birinchi kuni. Bo'sh bo'lsa, eng eski qarzli oyga taqsimlanadi.")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_payments",
        verbose_name="Qayd etgan",
    )
    note = models.CharField("Izoh", max_length=200, blank=True)
    cancelled_at = models.DateTimeField("Bekor qilingan vaqt", null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="cancelled_payments", verbose_name="Bekor qilgan xodim",
    )
    cancel_reason = models.CharField("Bekor qilish sababi", max_length=200, blank=True)

    objects = PaymentQuerySet.as_manager()

    class Meta:
        verbose_name = "To'lov"
        verbose_name_plural = "To'lovlar"
        ordering = ["-paid_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="payment_amount_positive"),
        ]

    def __str__(self):
        return f"{self.enrollment.student} — {self.amount} so'm"

    @property
    def is_cancelled(self) -> bool:
        return self.cancelled_at is not None

    def cancel(self, user, reason: str):
        """To'lovni o'chirmasdan bekor qiladi (sabab va kim qilgani yoziladi). Ikki marta bosilsa ham xavfsiz."""
        reason = clean_reason(reason, "Bekor qilish sababini yozing.")
        with transaction.atomic():
            changed = Payment.objects.filter(pk=self.pk, cancelled_at__isnull=True).update(
                cancelled_at=timezone.now(), cancelled_by=user, cancel_reason=reason,
            )
            if not changed:
                raise ValidationError("To'lov allaqachon bekor qilingan.")
            AuditLog.objects.create(
                user=user, action=AuditLog.Action.PAYMENT_CANCEL, payment=self,
                student=self.enrollment.student, reason=reason,
            )
        self.refresh_from_db()

    def correct(self, user, *, enrollment, amount, method, note, reason, paid_on=None):
        """Xato kiritilgan to'lovni tuzatadi: yozilish, summa, usul yoki izoh.

        Oldingi qiymatlar PaymentRevision tarixiga yoziladi, amal AuditLog ga tushadi.
        To'lov o'chirilmaydi. paid_on berilsa va boshqa kun bo'lsa, to'lov sanasi ham tuzatiladi (tarixda qoladi).
        """
        reason = clean_reason(reason, "Tahrirlash sababini yozing.")
        amount = Decimal(amount)
        if amount <= 0:
            raise ValidationError("Summa 0 dan katta bo'lishi kerak.")
        note = (note or "").strip()[:200]

        with transaction.atomic():
            # Qulf: bir vaqtda ikki xodim tahrirlasa, ikkinchisi eski qiymatni ko'rmasligi uchun
            current = Payment.objects.select_for_update().select_related("enrollment__student").get(pk=self.pk)
            if current.is_cancelled:
                raise ValidationError("Bekor qilingan to'lovni tahrirlab bo'lmaydi.")
            if enrollment.pk != current.enrollment_id and enrollment.status != Enrollment.Status.ACTIVE:
                raise ValidationError("To'lovni faqat faol yozilishga ko'chirish mumkin.")
            new_paid_at = current.paid_at
            if paid_on is not None and timezone.localtime(current.paid_at).date() != paid_on:
                new_paid_at = timezone.make_aware(datetime.combine(paid_on, time(12, 0)))
            if (current.enrollment_id, current.amount, current.method, current.note, current.paid_at) == (
                    enrollment.pk, amount, method, note, new_paid_at):
                raise ValidationError("O'zgarish kiritilmadi.")

            PaymentRevision.objects.create(
                payment=current, edited_by=user, reason=reason,
                old_enrollment_id=current.enrollment_id, old_amount=current.amount,
                old_method=current.method, old_note=current.note, old_paid_at=current.paid_at,
            )
            current.enrollment = enrollment
            current.amount = amount
            current.method = method
            current.note = note
            current.paid_at = new_paid_at
            current.save(update_fields=["enrollment", "amount", "method", "note", "paid_at"])
            AuditLog.objects.create(
                user=user, action=AuditLog.Action.PAYMENT_EDIT, payment=current,
                student=enrollment.student, reason=reason,
            )
        self.refresh_from_db()


class PaymentRevision(models.Model):
    """To'lov tahrirlanishidan oldingi qiymatlar. O'zgartirib yoki o'chirib bo'lmaydi."""

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="revisions", verbose_name="To'lov")
    edited_at = models.DateTimeField("Tahrirlangan vaqt", auto_now_add=True)
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="payment_revisions", verbose_name="Tahrirlagan xodim",
    )
    reason = models.CharField("Sabab", max_length=200)
    old_enrollment = models.ForeignKey(
        Enrollment, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name="Avvalgi yozilish",
    )
    old_amount = models.DecimalField("Avvalgi summa", max_digits=12, decimal_places=2)
    old_method = models.CharField("Avvalgi usul", max_length=20)
    old_note = models.CharField("Avvalgi izoh", max_length=200, blank=True)
    old_paid_at = models.DateTimeField("Avvalgi to'lov vaqti", null=True, blank=True)

    class Meta:
        verbose_name = "To'lov tahriri"
        verbose_name_plural = "To'lov tahrirlari"
        ordering = ["-edited_at"]

    def __str__(self):
        return f"{self.payment_id}: {self.old_amount} → {self.edited_at:%d.%m.%Y}"


class AuditLog(models.Model):
    """Muhim amallar tarixi: kim, qachon, nima qildi va nima uchun. O'zgartirib bo'lmaydi."""

    class Action(models.TextChoices):
        PAYMENT_CANCEL = "payment_cancel", "To'lov bekor qilindi"
        PAYMENT_EDIT = "payment_edit", "To'lov tahrirlandi"
        STUDENT_ARCHIVE = "student_archive", "Talaba arxivlandi"
        STUDENT_RESTORE = "student_restore", "Talaba arxivdan qaytarildi"
        ENROLLMENT_CANCEL = "enrollment_cancel", "Yozilish bekor qilindi (xato qo'shilgan)"
        PRICE_CHANGE = "price_change", "O'quvchi narxi o'zgartirildi"
        DISCOUNT_ADD = "discount_add", "Chegirma qo'shildi"
        DISCOUNT_STOP = "discount_stop", "Chegirma to'xtatildi"
        ADJUSTMENT_ADD = "adjustment_add", "Moliyaviy tuzatish yozildi"
        LESSON_CANCEL = "lesson_cancel", "Dars bekor qilinib ko'chirildi"
        MONTHS_CLOSED = "months_closed", "Oylar yopildi"
        LEGACY_DISCOUNT = "legacy_discount", "Eski chegirma ko'chirildi"
        EXPENSE_DELETE = "expense_delete", "Chiqim o'chirildi"
        ONLINE_PAYMENT = "online_payment", "Onlayn to'lov qabul qilindi"

    created_at = models.DateTimeField("Vaqt", auto_now_add=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="audit_entries", verbose_name="Xodim",
    )
    action = models.CharField("Amal", max_length=30, choices=Action.choices)
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Talaba")
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="To'lov")
    enrollment = models.ForeignKey(Enrollment, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+", verbose_name="Yozilish")
    reason = models.CharField("Sabab", max_length=200, blank=True)

    class Meta:
        verbose_name = "Amallar tarixi"
        verbose_name_plural = "Amallar tarixi"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%d.%m.%Y %H:%M} · {self.get_action_display()}"


class Test(models.Model):
    """Guruhdagi test (nazorat ishi, imtihon). Har bir o'quvchining balli TestResult da."""

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="tests", verbose_name="Guruh")
    title = models.CharField("Test nomi", max_length=150)
    date = models.DateField("Sana", default=timezone.localdate)
    max_score = models.PositiveSmallIntegerField(
        "Maksimal ball", default=100, validators=[MinValueValidator(1)],
    )
    created_at = models.DateTimeField("Yaratilgan vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "Test"
        verbose_name_plural = "Testlar"
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.group} · {self.title} ({self.date:%d.%m.%Y})"


class TestResult(models.Model):
    """Talabaning testdagi bali. Bitta testga bir talaba uchun bitta natija."""

    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="results", verbose_name="Test")
    enrollment = models.ForeignKey(
        Enrollment, on_delete=models.CASCADE, related_name="test_results", verbose_name="Yozilish",
    )
    score = models.DecimalField(
        "Ball", max_digits=5, decimal_places=1, validators=[MinValueValidator(Decimal("0"))],
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="recorded_test_results", verbose_name="Kiritgan xodim",
    )
    updated_at = models.DateTimeField("Yangilangan vaqt", auto_now=True)

    class Meta:
        verbose_name = "Test natijasi"
        verbose_name_plural = "Test natijalari"
        ordering = ["-test__date", "-test_id"]
        constraints = [
            models.UniqueConstraint(fields=["test", "enrollment"], name="unique_result_per_test"),
        ]

    def __str__(self):
        return f"{self.enrollment.student} · {self.test.title}: {self.score}"

    def clean(self):
        super().clean()
        if not self.test_id or not self.enrollment_id:
            return
        if self.enrollment.group_id != self.test.group_id:
            raise ValidationError("Talaba bu testning guruhiga yozilmagan.")
        if self.score is not None and self.score > self.test.max_score:
            raise ValidationError({"score": f"Ball {self.test.max_score} dan oshmasligi kerak."})

    @property
    def percent(self) -> Decimal:
        """Foizdagi natija: ball / maksimal ball * 100."""
        return (Decimal(100) * self.score / self.test.max_score).quantize(Decimal("0.1"))


card_validator = RegexValidator('^\\d{4}( ?\\d{4}){3}$', "Karta raqami 16 ta raqam bo'lishi kerak, masalan 8600 1234 5678 9012")
hex_color = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Rang #rrggbb ko'rinishida bo'lishi kerak, masalan #166534")


class ThemeSettings(models.Model):
    """Saytning ranglari. Bitta yozuv bo'ladi, admin paneldan o'zgartiriladi."""

    primary_color = models.CharField("Asosiy rang", max_length=7, validators=[hex_color], default="#166534",
                                     help_text="Tugmalar va sarlavhalar uchun, masalan #166534")
    accent_color = models.CharField("Urg'u rangi", max_length=7, validators=[hex_color], default="#16a34a",
                                    help_text="Havolalar va fokus uchun, masalan #16a34a")
    background_color = models.CharField("Fon rangi", max_length=7, validators=[hex_color], default="#f4f7f5",
                                        help_text="Sahifa foni, masalan #f4f7f5")

    payment_card = models.CharField(
        "To'lov kartasi raqami", max_length=19, blank=True, validators=[card_validator],
        help_text="Markaz qabul qiladigan karta, masalan 8600 1234 5678 9012",
    )
    card_holder = models.CharField("Karta egasi", max_length=100, blank=True)

    class Meta:
        verbose_name = "Sozlamalar"
        verbose_name_plural = "Sozlamalar"

    @property
    def card_display(self) -> str:
        digits = "".join(ch for ch in self.payment_card if ch.isdigit())
        return " ".join(digits[i:i + 4] for i in range(0, len(digits), 4))

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        """Sozlamani o'qiydi. Yozuv yo'q bo'lsa, standart qiymatlarni qaytaradi (bazaga yozmaydi)."""
        return cls.objects.filter(pk=1).first() or cls()

    @classmethod
    def get_or_create_default(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Ranglar sozlamasi"


class Notification(models.Model):
    """Xodimlar (ustoz va admin) uchun ichki xabarnoma. Masalan, ota-ona kelmaslik sababini yubordi."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications", verbose_name="Qabul qiluvchi",
    )
    message = models.TextField("Matn")
    attendance = models.ForeignKey(
        Attendance, on_delete=models.SET_NULL, null=True, blank=True, related_name="notifications", verbose_name="Davomat",
    )
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)
    is_read = models.BooleanField("O'qilgan", default=False)

    class Meta:
        verbose_name = "Bildirishnoma"
        verbose_name_plural = "Bildirishnomalar"
        ordering = ["-created_at"]

    def __str__(self):
        return self.message[:60]


class OutboxMessage(models.Model):
    """Telegram'ga yuboriladigan xabarlar navbati: veb so'rov Telegram'ni kutmaydi, bot jarayoni qayta urinib yuboradi."""

    class Status(models.TextChoices):
        PENDING = "pending", "Yuborilishi kutilmoqda"
        SENT = "sent", "Yuborildi"
        FAILED = "failed", "Yuborilmadi (urinishlar tugadi)"

    chat_id = models.BigIntegerField("Telegram chat")
    text = models.TextField("Matn")
    reply_markup = models.JSONField("Tugmalar", null=True, blank=True)
    status = models.CharField("Holat", max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    attempts = models.PositiveSmallIntegerField("Urinishlar", default=0)
    next_attempt_at = models.DateTimeField("Keyingi urinish", default=timezone.now, db_index=True)
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)
    sent_at = models.DateTimeField("Yuborilgan", null=True, blank=True)

    class Meta:
        verbose_name = "Chiquvchi xabar"
        verbose_name_plural = "Chiquvchi xabarlar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.chat_id}: {self.text[:40]} ({self.get_status_display()})"


class PanelLoginUse(models.Model):
    """Bot bergan kirish havolasi faqat bir marta ishlaydi: ishlatilgan belgilar shu yerda saqlanadi."""

    jti = models.CharField(max_length=64, unique=True)
    telegram_id = models.BigIntegerField()
    used_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ishlatilgan kirish havolasi"
        verbose_name_plural = "Ishlatilgan kirish havolalari"


class AttendanceRequest(models.Model):
    """Ustozning davomat so'rovi: yuborilgan davomatni tuzatish yoki qoldirilgan darsni to'ldirish.

    Ustoz faqat dars kuni davomat belgilay oladi; keyin xodim (admin/moliya) so'rov bo'yicha tuzatadi."""

    class Kind(models.TextChoices):
        FIX = "fix", "Yuborilgan davomatni tuzatish"
        MISSED = "missed", "Qoldirilgan davomatni kiritish"

    class Status(models.TextChoices):
        OPEN = "open", "Ko'rib chiqilmoqda"
        DONE = "done", "Bajarildi"
        REJECTED = "rejected", "Rad etildi"

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="attendance_requests", verbose_name="Guruh")
    lesson_date = models.DateField("Dars sanasi")
    kind = models.CharField("Turi", max_length=10, choices=Kind.choices)
    reason = models.CharField("Sabab", max_length=300)
    status = models.CharField("Holat", max_length=10, choices=Status.choices, default=Status.OPEN)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_requests",
                                     verbose_name="Kim so'radi")
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="+", verbose_name="Kim hal qildi")
    resolved_at = models.DateTimeField("Hal qilingan vaqt", null=True, blank=True)
    resolution_note = models.CharField("Izoh", max_length=300, blank=True, default="")

    class Meta:
        verbose_name = "Davomat so'rovi"
        verbose_name_plural = "Davomat so'rovlari"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["group", "lesson_date"], condition=models.Q(status="open"),
                                    name="one_open_attendance_request_per_lesson"),
        ]

    def __str__(self):
        return f"{self.group} {self.lesson_date} ({self.get_status_display()})"


class PaymentReminderLog(models.Model):
    """Oylik to'lov eslatmasi bir oyda bir marta yuborilishi uchun jurnal."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="payment_reminders", verbose_name="Talaba")
    month = models.DateField("Oy (1-kuni)")
    sent_at = models.DateTimeField("Yuborilgan", auto_now_add=True)

    class Meta:
        verbose_name = "To'lov eslatmasi"
        verbose_name_plural = "To'lov eslatmalari"
        constraints = [
            models.UniqueConstraint(fields=["student", "month"], name="unique_payment_reminder_per_month"),
        ]

    def __str__(self):
        return f"{self.student} — {self.month:%m.%Y}"


class DailyCode(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.PROTECT, null=True, blank=True, verbose_name="Tashkilot")
    """Kunlik ro'yxatdan o'tish kodi: faqat o'sha kuni amal qiladi."""

    valid_on = models.DateField("Amal qilish sanasi", unique=True)
    code = models.CharField("Kod", max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Kunlik kod"
        verbose_name_plural = "Kunlik kodlar"

    def __str__(self):
        return f"{self.valid_on}: {self.code}"


class RegistrationRequest(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.PROTECT, null=True, blank=True, verbose_name="Tashkilot")
    """Bot orqali kelgan o'quvchi so'rovi. Admin tasdiqlagunicha bazaga Student sifatida tushmaydi."""

    class Status(models.TextChoices):
        PENDING = "pending", "Kutilmoqda"
        APPROVED = "approved", "Tasdiqlangan"
        REJECTED = "rejected", "Rad etilgan"

    telegram_id = models.BigIntegerField("Telegram ID", db_index=True)
    full_name = models.CharField("F.I.Sh.", max_length=150)
    phone = models.CharField("Telefon", max_length=20)
    parent_phone = models.CharField("Ota-ona telefoni", max_length=20, blank=True)
    status = models.CharField("Holat", max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    student = models.ForeignKey(Student, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    groups = models.ManyToManyField(Group, blank=True, related_name="registration_requests",
                                    verbose_name="Tanlangan guruhlar")

    class Meta:
        verbose_name = "Ro'yxatdan o'tish so'rovi"
        verbose_name_plural = "Ro'yxatdan o'tish so'rovlari"
        ordering = ["-created_at"]


class Expense(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.PROTECT, null=True, blank=True, verbose_name="Tashkilot")
    """Markazning chiqimlari: ijara, kommunal, o'qituvchi oyligi va boshqalar."""

    class Category(models.TextChoices):
        RENT = "rent", "Ijara"
        UTILITY = "utility", "Kommunal to'lovlar"
        SALARY = "salary", "O'qituvchilar oyligi"
        MARKETING = "marketing", "Reklama"
        SUPPLIES = "supplies", "Jihoz va materiallar"
        OTHER = "other", "Boshqa"

    category = models.CharField("Turi", max_length=20, choices=Category.choices, default=Category.OTHER)
    title = models.CharField("Izoh / nomi", max_length=150)
    amount = models.DecimalField("Summa (so'm)", max_digits=12, decimal_places=2)
    spent_on = models.DateField("Sana")
    note = models.CharField("Qo'shimcha", max_length=200, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Chiqim"
        verbose_name_plural = "Chiqimlar"
        ordering = ["-spent_on", "-id"]

    def __str__(self):
        return f"{self.title}: {self.amount}"


class Organization(models.Model):
    """Tashkilot (o'quv markazi). Har bir tashkilot o'z ma'lumotlariga ega bo'ladi (multi-tenant asos)."""
    name = models.CharField("Nomi", max_length=150)
    slug = models.SlugField("Qisqa nom", max_length=60, unique=True)
    is_active = models.BooleanField("Faol", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Tashkilot"
        verbose_name_plural = "Tashkilotlar"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Branch(models.Model):
    """Tashkilotning filiali (o'quv markazi shahobchasi)."""
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="branches", verbose_name="Tashkilot")
    name = models.CharField("Filial nomi", max_length=150)
    address = models.CharField("Manzil", max_length=255, blank=True)
    is_active = models.BooleanField("Faol", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Filial"
        verbose_name_plural = "Filiallar"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["organization", "name"], name="unique_branch_name_per_org"),
        ]

    def __str__(self):
        return self.name


class TelegramAuthNonce(models.Model):
    """Bir marta ishlatilgan Telegram initData imzolari (replay himoyasi)."""
    hash_key = models.CharField(max_length=64, unique=True)
    used_at = models.DateTimeField(auto_now_add=True, db_index=True)


# ===================== v78: moliya tarixi (faqat qo'shiladi, o'tmish tahrirlanmaydi) =====================

class EnrollmentPrice(models.Model):
    """O'quvchining kelishilgan oylik narxi tarixi. Guruh narxi o'zgarsa, mavjud o'quvchilar o'zgarmaydi."""

    class Source(models.TextChoices):
        ENROLL = "enroll", "Yozilishda (guruh narxi)"
        ADMIN = "admin", "Admin o'zgartirdi"
        MIGRATION = "migration", "v78 ko'chirish (o'sha kungi guruh narxi)"

    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="price_history",
                                   verbose_name="Yozilish")
    monthly_price = models.DecimalField("Oylik narx (so'm)", max_digits=12, decimal_places=2)
    effective_month = models.DateField("Qaysi oydan")
    source = models.CharField("Manba", max_length=12, choices=Source.choices)
    reason = models.CharField("Sabab", max_length=200, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+", verbose_name="Kim")
    created_at = models.DateTimeField("Qachon", auto_now_add=True)

    class Meta:
        verbose_name = "Narx tarixi"
        verbose_name_plural = "Narx tarixi"
        ordering = ["enrollment_id", "effective_month"]
        constraints = [
            models.UniqueConstraint(fields=["enrollment", "effective_month"], name="unique_price_per_month"),
            models.CheckConstraint(condition=models.Q(monthly_price__gt=0), name="enrollment_price_positive"),
        ]


class EnrollmentDiscount(models.Model):
    """Chegirma: summa yoki foiz, har oy yoki bir martalik, muddatli. Faqat joriy/keyingi oydan qo'shiladi."""

    class Kind(models.TextChoices):
        FIXED = "fixed", "Summa (so'm)"
        PERCENT = "percent", "Foiz (%)"

    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="discounts",
                                   verbose_name="Yozilish")
    kind = models.CharField("Turi", max_length=8, choices=Kind.choices)
    value = models.DecimalField("Qiymati", max_digits=12, decimal_places=2)
    recurring = models.BooleanField("Har oy", default=True, help_text="O'chiq bo'lsa — faqat bitta oy uchun.")
    start_month = models.DateField("Boshlanish oyi")
    end_month = models.DateField("Tugash oyi", null=True, blank=True, help_text="Bo'sh = muddatsiz.")
    reason = models.CharField("Sabab", max_length=200)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+", verbose_name="Kim")
    created_at = models.DateTimeField("Qachon", auto_now_add=True)
    stopped_at = models.DateTimeField("To'xtatilgan", null=True, blank=True)
    stopped_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+", verbose_name="Kim to'xtatdi")
    stop_reason = models.CharField("To'xtatish sababi", max_length=200, blank=True)

    class Meta:
        verbose_name = "Chegirma"
        verbose_name_plural = "Chegirmalar"
        ordering = ["enrollment_id", "start_month", "id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(value__gt=0), name="discount_value_positive"),
            models.CheckConstraint(condition=models.Q(kind="fixed") | models.Q(value__lte=100),
                                   name="discount_percent_max_100"),
        ]

    def active_in(self, month) -> bool:
        return self.start_month <= month and (self.end_month is None or month <= self.end_month)


class FinancialAdjustment(models.Model):
    """Moliyaviy tuzatish: o'tgan oy summasini o'zgartirmaydi, alohida qator bo'lib qo'shiladi."""

    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="adjustments",
                                   verbose_name="Yozilish")
    month = models.DateField("Qaysi oyga tegishli")
    amount = models.DecimalField("Summa (+ qo'shimcha / − kamaytirish)", max_digits=12, decimal_places=2)
    reason = models.CharField("Sabab", max_length=200)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+", verbose_name="Kim")
    created_at = models.DateTimeField("Qachon", auto_now_add=True)

    class Meta:
        verbose_name = "Moliyaviy tuzatish"
        verbose_name_plural = "Moliyaviy tuzatishlar"
        ordering = ["enrollment_id", "month", "id"]
        constraints = [models.CheckConstraint(condition=~models.Q(amount=0), name="adjustment_not_zero")]


class MonthlyCharge(models.Model):
    """Yopilgan oy: summa muzlatilgan, keyingi narx/chegirma/kod o'zgarishlari unga ta'sir qilmaydi."""

    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="closed_months",
                                   verbose_name="Yozilish")
    month = models.DateField("Oy")
    base_price = models.DecimalField("Oylik narx", max_digits=12, decimal_places=2)
    lessons_billed = models.PositiveSmallIntegerField("To'lanadigan darslar", null=True, blank=True)
    lessons_total = models.PositiveSmallIntegerField("Jami darslar", null=True, blank=True)
    discount_amount = models.DecimalField("Chegirma", max_digits=12, decimal_places=2, default=0)
    amount = models.DecimalField("Oy summasi", max_digits=12, decimal_places=2)
    rule = models.CharField("Qoida", max_length=12)
    closed_at = models.DateTimeField("Yopilgan", auto_now_add=True)

    class Meta:
        verbose_name = "Yopilgan oy"
        verbose_name_plural = "Yopilgan oylar"
        ordering = ["enrollment_id", "month"]
        constraints = [models.UniqueConstraint(fields=["enrollment", "month"], name="unique_closed_month")]


class Homework(models.Model):
    """Ustoz beradigan uy vazifasi (guruh bo'yicha). Natijalar HomeworkResult da."""

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="homeworks", verbose_name="Guruh")
    title = models.CharField("Vazifa nomi", max_length=150)
    description = models.TextField("Tavsif", blank=True)
    link = models.URLField("Havola (ixtiyoriy)", blank=True)
    assigned_on = models.DateField("Berilgan sana", default=timezone.localdate)
    due_date = models.DateField("Topshirish muddati")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+", verbose_name="Bergan xodim")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Uy vazifasi"
        verbose_name_plural = "Uy vazifalari"
        ordering = ["-due_date", "-id"]

    def __str__(self):
        return f"{self.group} · {self.title}"


class HomeworkResult(models.Model):
    class Status(models.TextChoices):
        DONE = "done", "Bajardi"
        PARTIAL = "partial", "Qisman"
        MISSING = "missing", "Bajarmadi"

    homework = models.ForeignKey(Homework, on_delete=models.CASCADE, related_name="results", verbose_name="Vazifa")
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="homework_results",
                                   verbose_name="Yozilish")
    status = models.CharField("Holat", max_length=10, choices=Status.choices)
    note = models.CharField("Izoh", max_length=200, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Vazifa natijasi"
        verbose_name_plural = "Vazifa natijalari"
        constraints = [models.UniqueConstraint(fields=["homework", "enrollment"], name="unique_homework_result")]

    def __str__(self):
        return f"{self.enrollment.student} · {self.homework.title}: {self.get_status_display()}"


class Lead(models.Model):
    """Potensial o'quvchi: qo'ng'iroq → sinov darsi → yozilish voronkasi."""

    class Stage(models.TextChoices):
        NEW = "new", "Yangi"
        CONTACTED = "contacted", "Aloqa qilindi"
        TRIAL = "trial", "Sinov darsi"
        ENROLLED = "enrolled", "Yozildi"
        LOST = "lost", "Yo'qotildi"

    class Source(models.TextChoices):
        INSTAGRAM = "instagram", "Instagram"
        TELEGRAM = "telegram", "Telegram"
        FRIEND = "friend", "Tanish tavsiyasi"
        WALKIN = "walkin", "O'zi keldi"
        WEBSITE = "website", "Saytdan ariza"
        OTHER = "other", "Boshqa"

    full_name = models.CharField("F.I.Sh.", max_length=150)
    phone = models.CharField("Telefon", max_length=20)
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name="leads",
                               verbose_name="Qiziqqan fan")
    source = models.CharField("Manba", max_length=20, choices=Source.choices, default=Source.OTHER)
    stage = models.CharField("Bosqich", max_length=12, choices=Stage.choices, default=Stage.NEW, db_index=True)
    note = models.CharField("Izoh", max_length=300, blank=True)
    next_contact = models.DateField("Keyingi aloqa", null=True, blank=True)
    lost_reason = models.CharField("Yo'qotilish sababi", max_length=200, blank=True)
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                                verbose_name="Yozilgan o'quvchi")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="assigned_leads", verbose_name="Mas'ul menejer")
    trial_at = models.DateTimeField("Sinov darsi vaqti", null=True, blank=True)
    trial_reminded_on = models.DateField(null=True, blank=True, editable=False)
    callback_reminded_on = models.DateField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Lid"
        verbose_name_plural = "Lidlar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} ({self.get_stage_display()})"



class LeadNote(models.Model):
    """Lid bilan aloqa tarixi: qo'ng'iroq, xabar, uchrashuv va izohlar."""

    class Kind(models.TextChoices):
        CALL = "call", "Qo'ng'iroq"
        MESSAGE = "message", "Xabar"
        VISIT = "visit", "Uchrashuv"
        NOTE = "note", "Izoh"

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="notes")
    kind = models.CharField("Turi", max_length=10, choices=Kind.choices, default=Kind.CALL)
    text = models.CharField("Natija", max_length=300)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Lid aloqasi"
        verbose_name_plural = "Lid aloqalari"

    def __str__(self):
        return f"{self.lead_id}: {self.text[:30]}"

class TeacherRate(models.Model):
    """Ustoz oyligi qoidasi: tushumdan foiz, dars uchun yoki qat'iy oylik."""

    class Mode(models.TextChoices):
        PERCENT = "percent", "Tushumdan foiz"
        PER_LESSON = "per_lesson", "Har dars uchun"
        FIXED = "fixed", "Qat'iy oylik"

    teacher = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="salary_rate",
                                   verbose_name="Ustoz")
    mode = models.CharField("Qoida", max_length=12, choices=Mode.choices, default=Mode.PERCENT)
    rate = models.DecimalField("Qiymat (% yoki so'm)", max_digits=12, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Ustoz oylik qoidasi"
        verbose_name_plural = "Ustoz oylik qoidalari"

    def __str__(self):
        return f"{self.teacher}: {self.get_mode_display()} {self.rate}"


class SalaryPayout(models.Model):
    """Oy uchun ustozga to'langan oylik (chiqimlarda ham aks etadi)."""

    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="salary_payouts")
    month = models.DateField("Oy (1-kuni)")
    amount = models.DecimalField("Summa", max_digits=12, decimal_places=2)
    paid_on = models.DateField("To'langan sana", default=timezone.localdate)
    expense = models.OneToOneField(Expense, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    paid_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    class Meta:
        verbose_name = "Oylik to'lovi"
        verbose_name_plural = "Oylik to'lovlari"
        constraints = [models.UniqueConstraint(fields=["teacher", "month"], name="unique_salary_per_month")]

    def __str__(self):
        return f"{self.teacher} {self.month:%m.%Y}: {self.amount}"


class SmsLog(models.Model):
    """Yuborilgan (yoki yuborilmagan) SMS lar jurnali: xarajatni ko'rish va takror yuborishning oldini olish uchun."""

    class Status(models.TextChoices):
        PENDING = "pending", "Navbatda"
        SENT = "sent", "Yuborildi"
        FAILED = "failed", "Yuborilmadi"

    phone = models.CharField("Telefon", max_length=20)
    text = models.TextField("Matn")
    student = models.ForeignKey("core.Student", on_delete=models.SET_NULL, null=True, blank=True, related_name="sms_log")
    status = models.CharField("Holat", max_length=10, choices=Status.choices, db_index=True)
    error = models.CharField("Xato", max_length=200, blank=True)
    attempts = models.PositiveSmallIntegerField("Urinishlar", default=0)
    next_attempt_at = models.DateTimeField("Keyingi urinish", default=timezone.now, db_index=True)
    created_at = models.DateTimeField("Vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "SMS"
        verbose_name_plural = "SMS jurnali"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.phone}: {self.text[:30]} ({self.get_status_display()})"


class PromoCode(models.Model):
    """Promo-kod / «do'stini olib kel» chegirmasi: admin yaratadi, to'lov qabul qilishda yozilishga qo'llanadi."""

    class Kind(models.TextChoices):
        FIXED = "fixed", "Summa (so'm)"
        PERCENT = "percent", "Foiz (%)"

    code = models.CharField("Kod", max_length=30, unique=True, help_text="Masalan: DOST10 (katta-kichik harf farqi yo'q)")
    kind = models.CharField("Turi", max_length=10, choices=Kind.choices, default=Kind.PERCENT)
    value = models.DecimalField("Qiymat", max_digits=12, decimal_places=2, help_text="so'm yoki foiz")
    months = models.PositiveSmallIntegerField("Necha oyga", default=1, help_text="0 — muddatsiz (har oy)")
    max_uses = models.PositiveIntegerField("Eng ko'p necha marta", null=True, blank=True, help_text="Bo'sh — cheklanmagan")
    valid_until = models.DateField("Amal qilish muddati", null=True, blank=True, help_text="Bo'sh — muddatsiz")
    is_active = models.BooleanField("Faol", default=True)
    note = models.CharField("Izoh", max_length=150, blank=True, help_text="Masalan: Do'stini olib kelgan o'quvchi uchun")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Promo-kod"
        verbose_name_plural = "Promo-kodlar"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        self.code = (self.code or "").strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code

    @property
    def used(self) -> int:
        return self.redemptions.count()

    def problem(self, today=None, enrollment=None):
        """Qo'llab bo'lmasa — sabab matni, bo'lsa None."""
        today = today or timezone.localdate()
        if not self.is_active:
            return "Promo-kod faol emas."
        if self.valid_until and today > self.valid_until:
            return "Promo-kodning muddati tugagan."
        if self.max_uses is not None and self.used >= self.max_uses:
            return "Promo-kod limiti tugagan."
        if enrollment is not None and self.redemptions.filter(enrollment=enrollment).exists():
            return "Bu promo-kod shu yozilishga allaqachon qo'llangan."
        if self.kind == self.Kind.PERCENT and self.value > 100:
            return "Promo-kod foizi 100 dan oshib ketgan (adminga xabar bering)."
        return None


class PromoRedemption(models.Model):
    """Promo-kod qaysi yozilishga qachon va kim tomonidan qo'llangani."""
    promo = models.ForeignKey(PromoCode, on_delete=models.PROTECT, related_name="redemptions")
    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="promo_redemptions")
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        unique_together = [("promo", "enrollment")]
        verbose_name = "Promo-kod qo'llanishi"
        verbose_name_plural = "Promo-kod qo'llanishlari"


class CashClose(models.Model):
    """Kunlik kassa yopilishi: kun oxirida kutilgan summa (tizim hisobi) va haqiqiy sanalgan naqd pul solishtiriladi."""
    day = models.DateField("Kun", unique=True)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="+", verbose_name="Yopgan xodim")
    closed_at = models.DateTimeField("Yopilgan vaqt", auto_now_add=True)
    expected_cash = models.DecimalField("Kutilgan naqd", max_digits=12, decimal_places=2)
    expected_card = models.DecimalField("Kutilgan karta", max_digits=12, decimal_places=2, default=0)
    expected_transfer = models.DecimalField("Kutilgan o'tkazma", max_digits=12, decimal_places=2, default=0)
    counted_cash = models.DecimalField("Sanalgan naqd", max_digits=12, decimal_places=2)
    payments_count = models.PositiveIntegerField("To'lovlar soni", default=0)
    note = models.CharField("Izoh", max_length=200, blank=True)

    class Meta:
        verbose_name = "Kassa yopilishi"
        verbose_name_plural = "Kassa yopilishlari"
        ordering = ["-day"]

    @property
    def difference(self):
        """Sanalgan − kutilgan naqd: 0 — mos; manfiy — kam, musbat — ortiq."""
        return self.counted_cash - self.expected_cash

    @property
    def expected_total(self):
        return self.expected_cash + self.expected_card + self.expected_transfer

    def __str__(self):
        return f"Kassa {self.day:%d.%m.%Y}"


class OnlineTransaction(models.Model):
    """Payme / Click tranzaksiyasi (webhook). Bir (provider, external_id) bir marta; to'lov (Payment) faqat bir marta yaratiladi.

    Holatlar: created (yaratildi/tayyorlandi) -> performed (pul tushdi, Payment yaratildi) yoki cancelled (bekor).
    Bekor qilingan to'lov o'chirilmaydi: Payment.cancel orqali bekor deb belgilanadi.
    """

    class Provider(models.TextChoices):
        PAYME = "payme", "Payme"
        CLICK = "click", "Click"

    class State(models.TextChoices):
        CREATED = "created", "Yaratildi"
        PERFORMED = "performed", "To'landi"
        CANCELLED = "cancelled", "Bekor qilindi"

    provider = models.CharField("Provayder", max_length=10, choices=Provider.choices)
    external_id = models.CharField("Provayder tranzaksiya ID", max_length=64)
    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="online_transactions", verbose_name="Yozilish")
    amount = models.DecimalField("Summa (so'm)", max_digits=12, decimal_places=2)
    state = models.CharField("Holat", max_length=10, choices=State.choices, default=State.CREATED, db_index=True)
    provider_time_ms = models.BigIntegerField("Provayder vaqti (ms)", default=0)
    created_at = models.DateTimeField("Yaratilgan", default=timezone.now)
    performed_at = models.DateTimeField("To'langan", null=True, blank=True)
    cancelled_at = models.DateTimeField("Bekor qilingan", null=True, blank=True)
    reason = models.IntegerField("Bekor sababi (kod)", null=True, blank=True)
    payment = models.OneToOneField(Payment, on_delete=models.PROTECT, null=True, blank=True, related_name="online_transaction",
                                   verbose_name="To'lov")

    class Meta:
        verbose_name = "Onlayn tranzaksiya"
        verbose_name_plural = "Onlayn tranzaksiyalar"
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["provider", "external_id"], name="unique_online_tx")]

    def __str__(self):
        return f"{self.get_provider_display()} {self.external_id}: {self.amount} ({self.get_state_display()})"
