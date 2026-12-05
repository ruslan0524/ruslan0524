from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .names import normalize_username


class FlexibleUsernameBackend(ModelBackend):
    """Ismni katta-kichik harf, bo'shliq va apostrof turidan qat'i nazar topadi.

    Parol har doim to'g'ri tekshiriladi. Faqat foydalanuvchi nomini topish moslashuvchan.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)
        if username is None or password is None:
            return None

        key = normalize_username(username)
        user = None
        for candidate in UserModel.objects.all():
            if normalize_username(candidate.username) == key:
                user = candidate
                break

        if user is None:
            # Vaqt bo'yicha hujumni qiyinlashtirish uchun parol xeshi hisoblanadi
            UserModel().set_password(password)
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
