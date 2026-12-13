FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m bot && mkdir /data && chown bot:bot /data
COPY filenest ./filenest
USER bot
ENV DB_PATH=/data/filenest.sqlite3 PYTHONUNBUFFERED=1
CMD ["python", "-m", "filenest"]
