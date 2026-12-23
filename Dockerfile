FROM python:3.14-slim
WORKDIR /srv
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && useradd --create-home desk && mkdir .local && chown desk .local
COPY app app
COPY alembic alembic
COPY alembic.ini .
USER desk
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--no-access-log"]
