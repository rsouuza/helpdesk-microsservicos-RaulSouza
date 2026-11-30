import logging

from pydantic import ValidationError
from redis.exceptions import RedisError, ResponseError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from comum.config import FILA, GRUPO
from comum.eventos import EventoChamado, conectar
from servicos.notificacoes.modelos import Notificacao

log = logging.getLogger("uvicorn.error")


def criar_grupo(fila):
    try:
        fila.xgroup_create(FILA, GRUPO, id="0", mkstream=True)
    except ResponseError as erro:
        if "BUSYGROUP" not in str(erro):
            raise


def consumir_lote(Sessao, fila, espera=1000):
    lotes = fila.xreadgroup(GRUPO, "principal", {FILA: "0"}, count=50)
    if not any(mensagens for _, mensagens in lotes):
        argumentos = {"block": espera} if espera else {}
        lotes = fila.xreadgroup(GRUPO, "principal", {FILA: ">"}, count=50, **argumentos)
    quantidade = 0
    for _, mensagens in lotes:
        for mensagem_id, dados in mensagens:
            try:
                evento = EventoChamado.model_validate(dados)
            except ValidationError:
                fila.xadd("eventos:invalidos", {"mensagem_id": mensagem_id, "dados": str(dados)})
                fila.xack(FILA, GRUPO, mensagem_id)
                log.error("Evento inválido separado para verificação.")
                continue
            with Sessao() as db:
                existente = db.scalar(select(Notificacao).where(Notificacao.evento_id == evento.id))
                if existente is None:
                    db.add(Notificacao(evento_id=evento.id, tipo=evento.tipo, destinatario_id=evento.destinatario_id,
                                       mensagem=evento.mensagem, criada_em=evento.criado_em))
                    db.commit()
                    quantidade += 1
                    log.info("%s recebido para o usuário %s.", evento.tipo, evento.destinatario_id)
            fila.xack(FILA, GRUPO, mensagem_id)
    return quantidade


def executar(app, parada):
    fila = conectar()
    try:
        while not parada.is_set():
            try:
                criar_grupo(fila)
                consumir_lote(app.state.Sessao, fila)
            except (RedisError, SQLAlchemyError):
                log.warning("Não foi possível consumir a fila. Uma nova tentativa será feita.")
                parada.wait(2)
    finally:
        fila.close()
