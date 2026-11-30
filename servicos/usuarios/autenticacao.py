from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from comum.auth import ler_credenciais
from comum.banco import get_db
from servicos.usuarios.modelos import Usuario


def usuario_local(request: Request, credenciais=Depends(ler_credenciais), db: Session = Depends(get_db)):
    usuario_id, token = credenciais
    usuario = db.get(Usuario, usuario_id)
    if usuario is None or not usuario.ativo:
        raise HTTPException(401, "Faça login para continuar.", headers={"WWW-Authenticate": "Bearer"})
    return usuario
