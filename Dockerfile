FROM python:3.12-slim

# Run as non-root user (Pod Security Standards / Least Privilege)
RUN groupadd -r appgroup && useradd -r -g appgroup -u 10001 appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
RUN chown -R appuser:appgroup /app

USER 10001

ENV PYTHONUNBUFFERED=1
EXPOSE 5000

CMD ["python", "app.py"]
