FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY aquasense ./aquasense
COPY web ./web
RUN mkdir -p /app/data && useradd --create-home aqua && chown -R aqua:aqua /app
USER aqua
ENV AQUA_DB=/app/data/runs.sqlite3
EXPOSE 8000
CMD ["uvicorn","aquasense.api:app","--host","0.0.0.0","--port","8000"]
