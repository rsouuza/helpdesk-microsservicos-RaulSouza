from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field
from redis import Redis

from comum.config import REDIS_URL


class EventoChamado(BaseModel):
    id: str = Field(min_length=1, max_length=36)
    tipo: Literal["ChamadoAberto", "ChamadoAtribuido", "ChamadoResolvido"]
    destinatario_id: int = Field(gt=0)
    mensagem: str = Field(min_length=1, max_length=300)
    criado_em: datetime


def conectar():
    return Redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=2, socket_timeout=3)
