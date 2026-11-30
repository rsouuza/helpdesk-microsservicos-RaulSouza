import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

JWT_SEGREDO = os.getenv("JWT_SEGREDO", "")
if len(JWT_SEGREDO) < 32:
    raise RuntimeError("Defina JWT_SEGREDO no .env com pelo menos 32 caracteres. Execute python configurar.py.")

JWT_ALGORITMO = "HS256"
JWT_EMISSOR = "helpdesk-ti"
TOKEN_MINUTOS = int(os.getenv("TOKEN_MINUTOS", "60"))
LOGIN_MAX_FALHAS = int(os.getenv("LOGIN_MAX_FALHAS", "5"))
LOGIN_JANELA_SEGUNDOS = int(os.getenv("LOGIN_JANELA_SEGUNDOS", "300"))
TAMANHO_MAXIMO_REQUISICAO = 64 * 1024
DOCS_ATIVA = os.getenv("DOCS", "1") == "1"
TIMEOUT_HTTP = float(os.getenv("TIMEOUT_HTTP", "2"))
URLS = {nome: os.getenv(f"{nome.upper()}_URL", f"http://{nome}:8000") for nome in (
    "usuarios", "inventario", "chamados", "notificacoes"
)}
REDIS_URL = os.getenv("REDIS_URL", "redis://fila:6379/0")
FILA = "eventos:chamados"
GRUPO = "notificacoes"
