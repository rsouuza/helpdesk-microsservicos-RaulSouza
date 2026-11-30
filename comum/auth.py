from dataclasses import dataclass, field

import httpx
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from comum import tokens
from comum.http import consultar

esquema = HTTPBearer(auto_error=False)


@dataclass
class UsuarioAutenticado:
    id: int
    nome: str
    perfil: str
    token: str = field(repr=False)
    cliente: httpx.Client = field(repr=False)


def ler_credenciais(credenciais: HTTPAuthorizationCredentials | None = Depends(esquema)):
    if credenciais is None or credenciais.scheme.lower() != "bearer":
        raise HTTPException(401, "Faça login para continuar.", headers={"WWW-Authenticate": "Bearer"})
    try:
        usuario_id = tokens.ler(credenciais.credentials)
        if usuario_id <= 0:
            raise tokens.TokenInvalido()
    except tokens.TokenInvalido as erro:
        raise HTTPException(401, "Faça login para continuar.", headers={"WWW-Authenticate": "Bearer"}) from erro
    return usuario_id, credenciais.credentials


def usuario_atual(request: Request, credenciais=Depends(ler_credenciais)):
    usuario_id, token = credenciais
    dados = consultar(request.app.state.http, "usuarios", "/auth/eu", token)
    if dados.get("id") != usuario_id or dados.get("perfil") not in ("solicitante", "tecnico", "admin"):
        raise HTTPException(401, "Faça login para continuar.")
    return UsuarioAutenticado(dados["id"], dados["nome"], dados["perfil"], token, request.app.state.http)


def exigir_perfil(*perfis):
    def verificar(usuario=Depends(usuario_atual)):
        if usuario.perfil not in perfis:
            raise HTTPException(403, "Você não tem permissão para esta ação.")
        return usuario
    return verificar
