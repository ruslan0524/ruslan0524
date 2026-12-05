import logging

from django.contrib.auth import login
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Student, User
from .ratelimit import client_ip, rate_limit
from .telegram_auth import consume_init_data, verify_init_data

logger = logging.getLogger(__name__)


@require_GET
def tg_page(request):
    """Telegram Mini App kirish nuqtasi. Foydalanuvchi turiga qarab to'g'ri sahifaga yo'naltiriladi."""
    return render(request, "tg/index.html")


@csrf_exempt
@require_POST
@rate_limit("tg_auth", limit=120, window=60)
def tg_auth(request):
    """Telegram imzosini tekshiradi va roliga mos sessiya ochadi.

    Imzo Telegram tomonidan tasdiqlanadi, shuning uchun CSRF himoyasi bu yerda shart emas.
    """
    init_data = request.POST.get("init_data", "")
    tg_user = verify_init_data(init_data)
    if tg_user is None:
        return JsonResponse({"error": "unauthorized"}, status=401)

    telegram_id = tg_user["id"]
    user = User.objects.filter(telegram_id=telegram_id).first()
    if user and (user.is_superuser or user.role in (User.Role.ADMIN, User.Role.FINANCE, User.Role.TEACHER)):
        # Xodim sessiyasi: initData bir martalik. Lekin shu odamning o'z sessiyasida sahifa yangilansa (reload) kiraveradi.
        same_session = request.user.is_authenticated and request.user.pk == user.pk
        if not same_session and not consume_init_data(init_data):  # boshqa joydan qayta ishlatish — rad
            return JsonResponse({"error": "unauthorized"}, status=401)
        if user.role in (User.Role.ADMIN, User.Role.FINANCE) and not user.is_staff:
            user.is_staff = True  # admin sahifasiga (Django admin) kirish uchun
            user.save(update_fields=["is_staff"])
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return JsonResponse({"role": "staff", "redirect": "/dashboard/"})

    if Student.objects.filter(Q(telegram_id=telegram_id) | Q(parent_telegram_id=telegram_id)).exists():
        return JsonResponse({"role": "student", "redirect": "/portal/"})

    return JsonResponse({"error": "not_found"}, status=404)


PANEL_SALT = "zakovat-panel-login"


def make_panel_token(telegram_id: int) -> str:
    """Botda xodim uchun 5 daqiqalik, BIR MARTALIK kirish belgisi (har safar noyob jti bilan)."""
    import secrets
    from django.core.signing import TimestampSigner
    return TimestampSigner(salt=PANEL_SALT).sign(f"{int(telegram_id)}:{secrets.token_urlsafe(12)}")


@require_GET
@rate_limit("panel_login", limit=30, window=60)
def panel_login(request):
    """Bot bergan havola orqali brauzerda kirish. Belgi 5 daqiqa amal qiladi."""
    from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
    from django.http import HttpResponse
    from django.shortcuts import redirect

    from django.db import IntegrityError, transaction
    from .models import PanelLoginUse

    token = request.GET.get("t", "")
    try:
        raw = TimestampSigner(salt=PANEL_SALT).unsign(token, max_age=300)
        telegram_part, jti = raw.split(":", 1)
        telegram_id = int(telegram_part)
    except (BadSignature, SignatureExpired, ValueError):
        return HttpResponse("Havola eskirgan yoki noto'g'ri. Botdan yangi havola oling.", status=400)
    try:  # bir martalik: ikkinchi ochilishda rad etiladi
        with transaction.atomic():
            PanelLoginUse.objects.create(jti=jti[:64], telegram_id=telegram_id)
    except IntegrityError:
        logger.warning("panel_login: havola qayta ishlatildi (tg=%s ip=%s)", telegram_id, client_ip(request))
        return HttpResponse("Bu havola allaqachon ishlatilgan. Botdan yangi havola oling.", status=400)

    user = User.objects.filter(telegram_id=telegram_id).first()
    # next faqat /dashboard/ ichidagi manzil bo'lishi mumkin (ochiq yo'naltirishdan himoya)
    next_url = request.GET.get("next", "/dashboard/")
    if not (next_url.startswith("/dashboard/") and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})):
        next_url = "/dashboard/"
    if user is None or not (user.is_superuser or user.role in (User.Role.ADMIN, User.Role.FINANCE, User.Role.TEACHER)):
        # Talaba yoki ota-ona: kabinet (/portal/) sessiya orqali ochiladi
        students = list(Student.objects.filter(Q(telegram_id=telegram_id) | Q(parent_telegram_id=telegram_id))
                        .values_list("id", flat=True))
        if not students:
            return HttpResponse("Bu akkauntga ruxsat etilmagan.", status=403)
        request.session["portal_student_ids"] = students
        return redirect("/portal/")
    if user.role in (User.Role.ADMIN, User.Role.FINANCE) and not user.is_staff:
        user.is_staff = True
        user.save(update_fields=["is_staff"])
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    logger.info("panel_login: kirdi user=%s ip=%s", user.username, client_ip(request))
    return redirect(next_url)
