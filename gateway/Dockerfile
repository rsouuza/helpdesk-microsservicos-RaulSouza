FROM python:3.15-slim
RUN useradd --create-home --uid 10001 helpdesk
WORKDIR /app
COPY requirements.txt .
COPY gateway/requirements.txt ./gateway/requirements.txt
RUN pip install --no-cache-dir -r gateway/requirements.txt
COPY comum ./comum
COPY gateway ./gateway
USER helpdesk
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "gateway.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]
