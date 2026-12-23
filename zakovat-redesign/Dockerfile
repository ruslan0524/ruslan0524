FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput

# v107: konteyner root emas, oddiy «app» foydalanuvchisi ostida ishlaydi (kod va statik fayllar faqat o'qish uchun kerak;
# fayl keshi /tmp ga yoziladi). Migratsiya qoidasi (migrate --check) o'zgarmaydi.
RUN adduser --disabled-password --gecos "" app && chown -R app:app /app
USER app

# v77.1: migratsiya ishga tushishda AVTOMATIK BAJARILMAYDI. Bajarilmagan migratsiya bo'lsa, konteyner
# ishga tushmaydi (eski bazada yangi kod ishlab, ma'lumotni buzmasligi uchun). Migratsiya faqat
# ops/deploy.sh orqali: backup -> reja -> tasdiq -> migrate.
CMD ["sh", "-c", "python manage.py migrate --check || { echo 'XATO: bajarilmagan migratsiya bor. ops/deploy.sh orqali bajaring.' >&2; exit 1; }; exec gunicorn zakovat.wsgi:application --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS:-2} --threads ${GUNICORN_THREADS:-4} --timeout 60"]
