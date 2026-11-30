from sqlalchemy import select

from servicos.notificacoes.modelos import Notificacao


def listar(db, destinatario_id):
    return list(db.scalars(select(Notificacao).where(Notificacao.destinatario_id == destinatario_id).order_by(Notificacao.id)))
