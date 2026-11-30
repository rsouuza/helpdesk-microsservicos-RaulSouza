import os
from contextlib import ExitStack

os.environ["JWT_SEGREDO"] = "chave-exclusiva-dos-testes-com-mais-de-32-caracteres"
os.environ["DADOS_EXEMPLO"] = "0"
os.environ["EVENTOS_ATIVOS"] = "0"

import fakeredis
import httpx
import pytest
from fastapi.testclient import TestClient

from gateway.main import criar_app as criar_gateway
from servicos.chamados.eventos import publicar_pendentes
from servicos.chamados.main import criar_app as criar_chamados
from servicos.inventario.main import criar_app as criar_inventario
from servicos.notificacoes.consumidor import consumir_lote, criar_grupo
from servicos.notificacoes.main import criar_app as criar_notificacoes
from servicos.usuarios import limite, servico as usuarios
from servicos.usuarios.esquemas import UsuarioCriar
from servicos.usuarios.main import criar_app as criar_usuarios

SENHA = "Senha123"


@pytest.fixture
def rede(tmp_path, monkeypatch):
    monkeypatch.setenv("DADOS_EXEMPLO", "0")
    monkeypatch.setenv("EVENTOS_ATIVOS", "0")
    limite.limpar_tudo()
    fabricas = {"usuarios": criar_usuarios, "inventario": criar_inventario,
                "chamados": criar_chamados, "notificacoes": criar_notificacoes}
    apps = {nome: fabrica(f"sqlite:///{(tmp_path / (nome + '.db')).as_posix()}") for nome, fabrica in fabricas.items()}
    clientes = {}
    indisponiveis = set()
    requisicoes = []

    def enviar(request):
        nome = request.url.host
        requisicoes.append((nome, request.url.path, request.headers.get("Authorization")))
        if nome in indisponiveis:
            raise httpx.ConnectError("Serviço parado", request=request)
        resposta = clientes[nome].request(request.method, str(request.url), content=request.content,
                                          headers=dict(request.headers))
        return httpx.Response(resposta.status_code, content=resposta.content, headers=resposta.headers)

    with ExitStack() as pilha:
        for nome, app in apps.items():
            clientes[nome] = pilha.enter_context(TestClient(app))
        for app in apps.values():
            app.state.http.close()
            app.state.http = httpx.Client(transport=httpx.MockTransport(enviar), timeout=2)
        gateway = criar_gateway()
        cliente = pilha.enter_context(TestClient(gateway))
        original = gateway.state.http
        cliente.portal.call(original.aclose)
        gateway.state.http = httpx.AsyncClient(transport=httpx.MockTransport(enviar), timeout=2)
        fila = fakeredis.FakeRedis(decode_responses=True)
        criar_grupo(fila)
        yield {"apps": apps, "clientes": clientes, "cliente": cliente, "gateway": gateway,
               "indisponiveis": indisponiveis, "requisicoes": requisicoes, "fila": fila}
        fila.close()


@pytest.fixture
def cliente(rede):
    return rede["cliente"]


@pytest.fixture
def sessao(rede):
    return rede["apps"]["usuarios"].state.Sessao


@pytest.fixture
def contas(sessao, cliente):
    with sessao() as db:
        for nome, email, perfil in (("Admin", "admin@x.com", "admin"), ("Ana", "ana@x.com", "solicitante"),
                                    ("Bia", "bia@x.com", "solicitante"), ("Carla", "carla@x.com", "tecnico")):
            usuarios.criar(db, UsuarioCriar(nome=nome, email=email, perfil=perfil, senha=SENHA))
    resultado = {}
    for apelido in ("admin", "ana", "bia", "carla"):
        resposta = cliente.post("/auth/login", json={"email": f"{apelido}@x.com", "senha": SENHA})
        assert resposta.status_code == 200, resposta.text
        dados = resposta.json()
        resultado[apelido] = {"headers": {"Authorization": f"Bearer {dados['access_token']}"}, "id": dados["usuario"]["id"]}
    return resultado


@pytest.fixture
def ativo(cliente, contas):
    resposta = cliente.post("/ativos", headers=contas["carla"]["headers"],
                            json={"patrimonio": "PAT-1", "tipo": "computador", "descricao": "Desktop", "setor": "TI"})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


@pytest.fixture
def entregar_eventos(rede):
    def entregar():
        publicar_pendentes(rede["apps"]["chamados"].state.Sessao, rede["fila"])
        return consumir_lote(rede["apps"]["notificacoes"].state.Sessao, rede["fila"], espera=0)
    return entregar
