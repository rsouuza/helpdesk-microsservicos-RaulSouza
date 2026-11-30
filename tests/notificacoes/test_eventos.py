from unittest.mock import Mock

import pytest
from redis.exceptions import ConnectionError
from sqlalchemy import func, select

from comum.config import FILA
from servicos.chamados.eventos import EventoPendente, publicar_pendentes
from servicos.notificacoes.consumidor import consumir_lote
from servicos.notificacoes.modelos import Notificacao


def abrir(cliente, contas):
    return cliente.post("/chamados", headers=contas["ana"]["headers"], json={
        "titulo": "Problema no sistema", "descricao": "Não consigo acessar", "prioridade": "baixa",
    })


def test_chamado_abre_com_notificacoes_fora_do_ar(rede, cliente, contas, entregar_eventos):
    rede["indisponiveis"].add("notificacoes")
    assert abrir(cliente, contas).status_code == 201
    assert publicar_pendentes(rede["apps"]["chamados"].state.Sessao, rede["fila"]) == 1
    rede["indisponiveis"].clear()
    assert entregar_eventos() == 1
    avisos = cliente.get("/notificacoes", headers=contas["ana"]["headers"]).json()
    assert len(avisos) == 1


def test_queda_da_fila_preserva_evento_e_reenvia(rede, cliente, contas, entregar_eventos):
    assert abrir(cliente, contas).status_code == 201
    Sessao = rede["apps"]["chamados"].state.Sessao
    fila_fora_do_ar = Mock()
    fila_fora_do_ar.xadd.side_effect = ConnectionError("Fila fora do ar")
    with pytest.raises(ConnectionError):
        publicar_pendentes(Sessao, fila_fora_do_ar)
    with Sessao() as db:
        assert db.scalar(select(EventoPendente)).enviado is False
    assert entregar_eventos() == 1
    with Sessao() as db:
        assert db.scalar(select(EventoPendente)).enviado is True


def test_evento_duplicado_nao_duplica_notificacao(rede, cliente, contas, entregar_eventos):
    abrir(cliente, contas)
    entregar_eventos()
    _, dados = rede["fila"].xrange(FILA)[0]
    rede["fila"].xadd(FILA, dados)
    assert entregar_eventos() == 0
    with rede["apps"]["notificacoes"].state.Sessao() as db:
        assert db.scalar(select(func.count()).select_from(Notificacao)) == 1


def test_evento_sem_confirmacao_e_reprocessado(rede, cliente, contas, monkeypatch):
    abrir(cliente, contas)
    publicar_pendentes(rede["apps"]["chamados"].state.Sessao, rede["fila"])
    confirmar = rede["fila"].xack
    monkeypatch.setattr(rede["fila"], "xack", Mock(side_effect=ConnectionError("Conexão perdida")))
    Sessao = rede["apps"]["notificacoes"].state.Sessao
    with pytest.raises(ConnectionError):
        consumir_lote(Sessao, rede["fila"], espera=0)
    monkeypatch.setattr(rede["fila"], "xack", confirmar)
    assert consumir_lote(Sessao, rede["fila"], espera=0) == 0
    with Sessao() as db:
        assert db.scalar(select(func.count()).select_from(Notificacao)) == 1


def test_evento_invalido_nao_bloqueia_os_demais(rede, cliente, contas, entregar_eventos):
    rede["fila"].xadd(FILA, {"tipo": "desconhecido"})
    abrir(cliente, contas)
    assert entregar_eventos() == 1
    assert rede["fila"].xlen("eventos:invalidos") == 1
