import logging
from datetime import datetime
from uuid import uuid4

from redis.exceptions import RedisError
from sqlalchemy import Boolean, DateTime, String, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Mapped, mapped_column

from comum.config import FILA
from comum.eventos import conectar
from servicos.chamados.banco import Base

log = logging.getLogger("chamados.eventos")


class EventoPendente(Base):
    __tablename__ = "eventos_pendentes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tipo: Mapped[str] = mapped_column(String(40))
    destinatario_id: Mapped[int]
    mensagem: Mapped[str] = mapped_column(String(300))
    criado_em: Mapped[datetime] = mapped_column(DateTime)
    enviado: Mapped[bool] = mapped_column(Boolean, default=False)


def notificar(db, tipo, destinatario_id, mensagem):
    db.add(EventoPendente(id=str(uuid4()), tipo=tipo, destinatario_id=destinatario_id,
                         mensagem=mensagem, criado_em=datetime.now(), enviado=False))


def publicar_pendentes(Sessao, fila):
    enviados = 0
    with Sessao() as db:
        pendentes = list(db.scalars(select(EventoPendente).where(EventoPendente.enviado.is_(False))
                                   .order_by(EventoPendente.criado_em).limit(100)))
        for evento in pendentes:
            fila.xadd(FILA, {"id": evento.id, "tipo": evento.tipo, "destinatario_id": evento.destinatario_id,
                            "mensagem": evento.mensagem, "criado_em": evento.criado_em.isoformat()})
            evento.enviado = True
            db.commit()
            enviados += 1
    return enviados


def executar(app, parada):
    fila = conectar()
    try:
        while not parada.is_set():
            try:
                publicar_pendentes(app.state.Sessao, fila)
            except (RedisError, SQLAlchemyError):
                log.warning("Fila indisponível. Os eventos permanecem salvos para nova tentativa.")
            parada.wait(1)
    finally:
        fila.close()
