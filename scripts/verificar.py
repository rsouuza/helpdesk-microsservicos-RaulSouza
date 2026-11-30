import argparse
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import uuid4

raiz = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://localhost:8000")
parser.add_argument("--falhas", action="store_true")
args = parser.parse_args()
conexao = build_opener(ProxyHandler({}))
senha = os.getenv("SENHA_EXEMPLO", "Helpdesk2026")
if not os.getenv("SENHA_EXEMPLO") and (raiz / ".env").exists():
    for linha in (raiz / ".env").read_text(encoding="utf-8").splitlines():
        if linha.startswith("SENHA_EXEMPLO="):
            senha = linha.partition("=")[2].strip().strip("\"'")


def requisitar(metodo, caminho, dados=None, token=None, esperado=200):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    corpo = json.dumps(dados).encode() if dados is not None else None
    pedido = Request(args.url + caminho, data=corpo, headers=headers, method=metodo)
    try:
        resposta = conexao.open(pedido, timeout=10)
    except HTTPError as erro:
        resposta = erro
    resultado = json.loads(resposta.read())
    assert resposta.code == esperado, (metodo, caminho, resposta.code, resultado)
    return resultado


def login(email):
    return requisitar("POST", "/auth/login", {"email": email, "senha": senha})


def compose(*argumentos):
    subprocess.run(["docker", "compose", *argumentos], cwd=raiz, check=True)


def aguardar(funcao, segundos=20):
    fim = time.monotonic() + segundos
    while time.monotonic() < fim:
        try:
            if funcao():
                return
        except (AssertionError, OSError):
            pass
        time.sleep(0.3)
    raise AssertionError("O resultado esperado não chegou dentro do prazo.")


carla = login("carla@empresa.com")
ana = login("ana@empresa.com")
bruno = login("bruno@empresa.com")
tecnico = carla["access_token"]
solicitante = ana["access_token"]
for rota in ("/usuarios", "/ativos", "/chamados", "/notificacoes"):
    requisitar("GET", rota, esperado=401)

codigo = uuid4().hex[:10]
ativo = requisitar("POST", "/ativos", {"patrimonio": "TESTE-" + codigo, "tipo": "computador", "descricao": "Computador de teste", "setor": "TI"}, tecnico, 201)
dados = {"titulo": "Verificação " + codigo, "descricao": "Teste do fluxo completo pelo gateway", "prioridade": "critica", "ativo_id": ativo["id"]}
chamado = requisitar("POST", "/chamados", dados, solicitante, 201)
cid = chamado["id"]
assert (datetime.fromisoformat(chamado["prazo_sla"]) - datetime.fromisoformat(chamado["criado_em"])).total_seconds() == 4 * 3600
requisitar("GET", f"/chamados/{cid}", token=bruno["access_token"], esperado=404)
requisitar("POST", f"/chamados/{cid}/comentarios", {"texto": "Verificando o equipamento."}, tecnico, 201)
requisitar("PATCH", f"/chamados/{cid}/atribuir", {"tecnico_id": carla["usuario"]["id"]}, tecnico)
requisitar("PATCH", f"/chamados/{cid}/status", {"status": "resolvido"}, tecnico)
fechado = requisitar("PATCH", f"/chamados/{cid}/status", {"status": "fechado"}, solicitante)
assert fechado["status"] == "fechado"
assert len(fechado["comentarios"]) == 1
assert requisitar("GET", "/chamados/painel", token=tecnico)["total"] > 0
aguardar(lambda: any(a["tipo"] == "ChamadoResolvido" and f"#{cid} " in a["mensagem"] for a in requisitar("GET", "/notificacoes", token=solicitante)))
print("Fluxo completo, SLA, comentários, permissões e notificações: OK", flush=True)

if args.falhas:
    try:
        compose("stop", "inventario")
        requisitar("GET", "/usuarios", token=tecnico)
        requisitar("GET", "/chamados", token=tecnico)
        resposta = requisitar("POST", "/chamados", dados, solicitante, 503)
        assert "inventario" in resposta["detail"]
        assert requisitar("GET", "/saude")["servicos"]["inventario"] == "indisponivel"
        print("Falha do Inventário isolada e tratada: OK", flush=True)
    finally:
        compose("start", "inventario")
    aguardar(lambda: requisitar("GET", "/saude")["status"] == "ok")

    try:
        compose("stop", "usuarios")
        resposta = requisitar("POST", "/chamados", dados, solicitante, 503)
        assert "usuarios" in resposta["detail"]
        print("Falha de Usuários tratada: OK", flush=True)
    finally:
        compose("start", "usuarios")
    aguardar(lambda: requisitar("GET", "/saude")["status"] == "ok")

    try:
        compose("stop", "notificacoes", "fila")
        novo = requisitar("POST", "/chamados", {**dados, "titulo": "Fila parada " + codigo}, solicitante, 201)
        print("Chamado aberto com fila e Notificações paradas: OK", flush=True)
    finally:
        compose("start", "fila", "notificacoes")
    aguardar(lambda: any(f"#{novo['id']} " in a["mensagem"] for a in requisitar("GET", "/notificacoes", token=solicitante)))
    print("Eventos recuperados depois do retorno da fila: OK", flush=True)

assert requisitar("GET", "/saude")["status"] == "ok"
print("Verificação concluída.", flush=True)
