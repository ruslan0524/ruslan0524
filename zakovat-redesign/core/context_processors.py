from django.db import OperationalError, ProgrammingError

from .models import ThemeSettings


def theme(request):
    """Har bir shablonda {{ theme.primary_color }} va hokazo mavjud bo'ladi."""
    try:
        return {"theme": ThemeSettings.load()}
    except (OperationalError, ProgrammingError):
        # Migratsiya hali bajarilmagan bo'lsa, standart ranglar ishlatiladi
        return {"theme": ThemeSettings()}
