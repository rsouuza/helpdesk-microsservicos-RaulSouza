from fastapi import HTTPException

from comum.http import consultar


def obter_ativo(usuario, ativo_id):
    return consultar(usuario.cliente, "inventario", f"/ativos/{ativo_id}", usuario.token)


def obter_tecnico(usuario, tecnico_id):
    tecnico = consultar(usuario.cliente, "usuarios", f"/usuarios/{tecnico_id}", usuario.token)
    if tecnico["perfil"] != "tecnico":
        raise HTTPException(422, f"Usuário {tecnico_id} não é técnico.")
    return tecnico
