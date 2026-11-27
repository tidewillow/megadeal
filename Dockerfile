FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY megadeal /app/megadeal
COPY docs /app/docs
COPY config.example.yaml /app/config.example.yaml
RUN mkdir /data && chown 10001:10001 /data
ENV PYTHONPATH=/app PYTHONDONTWRITEBYTECODE=1 MEGADEAL_READ_ONLY=1
USER 10001:10001
WORKDIR /data
EXPOSE 8000
CMD ["python", "-m", "megadeal", "--ui-only", "--host", "0.0.0.0", "--config", "/app/config.example.yaml"]
