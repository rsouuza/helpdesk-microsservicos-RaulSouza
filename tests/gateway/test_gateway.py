from pathlib import Path

import pytest
import yaml


def test_tela_e_arquivos_estaticos(cliente):
    for caminho in ("/", "/app.js", "/estilo.css"):
        assert cliente.get(caminho).status_code == 200
    assert "Raul Souza" in cliente.get("/").text


def test_documentacao_reune_as_rotas_dos_servicos(cliente):
    caminhos = cliente.get("/openapi.json").json()["paths"]
    assert {"/auth/login", "/usuarios", "/ativos", "/chamados", "/notificacoes"} <= set(caminhos)
    assert cliente.get("/docs").status_code == 200


def test_saude_identifica_servico_parado(rede, cliente):
    assert cliente.get("/saude").json()["status"] == "ok"
    rede["indisponiveis"].add("inventario")
    dados = cliente.get("/saude").json()
    assert dados["status"] == "degradado"
    assert dados["servicos"]["inventario"] == "indisponivel"
    assert dados["servicos"]["usuarios"] == "ok"


def test_rota_desconhecida_nao_e_encaminhada(cliente):
    assert cliente.get("/qualquer/rota").status_code == 404


def test_somente_gateway_publica_porta():
    compose = yaml.safe_load((Path(__file__).resolve().parents[2] / "docker-compose.yml").read_text(encoding="utf-8"))
    expostos = {nome for nome, servico in compose["services"].items() if servico.get("ports")}
    assert expostos == {"gateway"}
    volumes = [compose["services"][nome]["volumes"][0].split(":")[0] for nome in ("usuarios", "inventario", "chamados", "notificacoes")]
    assert len(set(volumes)) == 4


@pytest.mark.parametrize("nome", ["usuarios", "inventario", "chamados", "notificacoes"])
def test_servico_tem_saude_propria(rede, nome):
    resposta = rede["clientes"][nome].get("/saude")
    assert resposta.status_code == 200
    assert resposta.json() == {"servico": nome, "status": "ok"}
