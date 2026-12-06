# Нақты нұсқа бекітілген базалық бейне (latest қолданылмайды)
FROM python:3.12.8-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# root емес пайдаланушы (UID 10001), shell-ге кіру жоқ
RUN groupadd --system --gid 10001 appuser \
 && useradd --system --uid 10001 --gid appuser --no-create-home \
            --shell /usr/sbin/nologin appuser

# 1-қабат: тәуелділіктер (requirements.txt өзгермесе, кэштен алынады)
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2-қабат: қолданба коды (жиі өзгереді, сондықтан соңында)
COPY --chown=appuser:appuser app.py pricing.py schema.sql ./

USER appuser
EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=3s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request as u,sys; sys.exit(0 if u.urlopen('http://127.0.0.1:8080/health',timeout=2).status==200 else 1)"

CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--timeout", "30", "app:app"]
