import secrets
import re
from pathlib import Path

raiz = Path(__file__).resolve().parent
destino = raiz / ".env"
modelo = (destino if destino.exists() else raiz / ".env.example").read_text(encoding="utf-8")
chave = re.search(r"^JWT_SEGREDO=(.*)$", modelo, flags=re.MULTILINE)
if chave and len(chave.group(1).strip().strip("\"'")) >= 32:
    print("O arquivo .env já está configurado.")
else:
    valor = "JWT_SEGREDO=" + secrets.token_urlsafe(48)
    if chave:
        modelo = re.sub(r"^JWT_SEGREDO=.*$", valor, modelo, count=1, flags=re.MULTILINE)
    else:
        modelo = modelo.rstrip() + "\n" + valor + "\n"
    destino.write_text(modelo, encoding="utf-8")
    print("Arquivo .env configurado. Execute docker compose up --build.")
