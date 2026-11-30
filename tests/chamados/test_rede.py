import httpx
import pytest
from sqlalchemy import inspect


def abrir(cliente, headers, ativo_id=None):
    return cliente.post("/chamados", headers=headers, json={
        "titulo": "Falha de conexão", "descricao": "Equipamento sem acesso", "prioridade": "alta", "ativo_id": ativo_id,
    })


def test_queda_do_inventario_nao_para_usuarios_e_chamados(rede, cliente, contas, ativo):
    h = contas["ana"]["headers"]
    rede["indisponiveis"].add("inventario")
    assert cliente.get("/usuarios", headers=h).status_code == 200
    assert cliente.get("/chamados", headers=h).status_code == 200
    resposta = abrir(cliente, h, ativo["id"])
    assert resposta.status_code == 503
    assert "inventario" in resposta.json()["detail"]
    assert abrir(cliente, h).status_code == 201


def test_queda_de_usuarios_retorna_erro_claro(rede, cliente, contas):
    rede["indisponiveis"].add("usuarios")
    resposta = abrir(cliente, contas["ana"]["headers"])
    assert resposta.status_code == 503
    assert "usuarios" in resposta.json()["detail"]


def test_token_e_repassado_ao_consultar_equipamento_e_tecnico(rede, cliente, contas, ativo):
    h = contas["carla"]["headers"]
    chamado = abrir(cliente, h, ativo["id"]).json()
    cliente.patch(f"/chamados/{chamado['id']}/atribuir", headers=h, json={"tecnico_id": contas["carla"]["id"]})
    requisicoes = rede["requisicoes"]
    assert ("inventario", f"/ativos/{ativo['id']}", h["Authorization"]) in requisicoes
    assert ("usuarios", f"/usuarios/{contas['carla']['id']}", h["Authorization"]) in requisicoes


def test_bancos_so_contem_tabelas_do_proprio_servico(rede):
    tabelas = {"usuarios": {"usuarios"}, "inventario": {"ativos"},
               "chamados": {"chamados", "comentarios", "eventos_pendentes"}, "notificacoes": {"notificacoes"}}
    for nome, app in rede["apps"].items():
        inspetor = inspect(app.state.engine)
        assert set(inspetor.get_table_names()) == tabelas[nome]
        for tabela in tabelas[nome]:
            for chave in inspetor.get_foreign_keys(tabela):
                assert chave["referred_table"] in tabelas[nome]
    assert inspect(rede["apps"]["chamados"].state.engine).get_foreign_keys("comentarios")[0]["referred_table"] == "chamados"


@pytest.mark.parametrize("falha", [httpx.ReadTimeout, httpx.ConnectError])
def test_timeout_entre_servicos_retorna_503(rede, cliente, contas, ativo, falha):
    app = rede["apps"]["chamados"]
    anterior = app.state.http

    def enviar(request):
        if request.url.host == "inventario":
            raise falha("Sem resposta", request=request)
        return anterior.send(request)

    app.state.http = httpx.Client(transport=httpx.MockTransport(enviar), timeout=2)
    try:
        resposta = abrir(cliente, contas["ana"]["headers"], ativo["id"])
        assert resposta.status_code == 503
    finally:
        app.state.http.close()
        app.state.http = anterior
