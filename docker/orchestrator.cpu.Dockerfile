FROM python:3.11-slim

WORKDIR /app

COPY orchestrator/requirements.cpu.txt .
RUN pip3 install --no-cache-dir -r requirements.cpu.txt

COPY orchestrator/ .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4", "--timeout-keep-alive", "65"]
