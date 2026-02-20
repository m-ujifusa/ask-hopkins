FROM python:3.11-slim

WORKDIR /app

COPY ingestion/requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

COPY ingestion/ .

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "2", "--timeout-keep-alive", "65"]