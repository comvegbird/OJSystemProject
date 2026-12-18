FROM python:3.12.12-slim-bookworm

RUN pip install --no-cache-dir docker==7.1.0 pika==1.3.2 requests==2.32.3

WORKDIR /app
COPY worker.py sandbox.py /app/

CMD ["python", "/app/worker.py"]
