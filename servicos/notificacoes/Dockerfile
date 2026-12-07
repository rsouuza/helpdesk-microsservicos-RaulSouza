FROM python:3.15-slim
RUN useradd --create-home --uid 10001 helpdesk && mkdir /dados && chown helpdesk /dados
WORKDIR /app
COPY requirements.txt .
COPY servicos/notificacoes/requirements.txt ./servicos/notificacoes/requirements.txt
RUN pip install --no-cache-dir -r servicos/notificacoes/requirements.txt
COPY comum ./comum
COPY servicos/__init__.py ./servicos/__init__.py
COPY servicos/notificacoes ./servicos/notificacoes
USER helpdesk
ENV DATABASE_URL=sqlite:////dados/notificacoes.db PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "servicos.notificacoes.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]
