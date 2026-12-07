# Solo libreria standard di Python: nessun pip, immagine piccola.
FROM python:3.12-slim
WORKDIR /app
COPY flutterwork_bot/ ./flutterwork_bot/
COPY config.example.json testi.json ./
ENV PYTHONUNBUFFERED=1 DATI_DIR=/dati TZ=Europe/Rome
RUN useradd -r -u 10001 bot && mkdir -p /dati && chown bot /dati
USER bot
CMD ["python", "-m", "flutterwork_bot"]
