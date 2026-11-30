from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from comum.auth import usuario_atual
from comum.banco import get_db
from servicos.notificacoes import servico
from servicos.notificacoes.esquemas import NotificacaoSaida
from comum.auth import UsuarioAutenticado as Usuario

router = APIRouter(prefix="/notificacoes", tags=["Notificações"])


@router.get("", response_model=list[NotificacaoSaida])
def minhas_notificacoes(usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):

    return servico.listar(db, usuario.id)
