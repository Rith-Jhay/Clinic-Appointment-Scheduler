FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python manage.py collectstatic --noinput && rm -f .dev-secret-key && useradd app && mkdir /data && chown app /data
USER app
ENV DJANGO_DEBUG=0 DJANGO_DB_PATH=/data/db.sqlite3
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn clinic.wsgi --bind 0.0.0.0:8000"]
