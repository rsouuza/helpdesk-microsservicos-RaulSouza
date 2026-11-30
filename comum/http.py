import httpx
from fastapi import HTTPException

from comum.config import URLS


def consultar(cliente, servico, caminho, token):
    try:
        resposta = cliente.get(URLS[servico] + caminho, headers={"Authorization": f"Bearer {token}"})
    except httpx.RequestError as erro:
        raise HTTPException(503, f"Serviço de {servico} indisponível. Tente novamente em instantes.") from erro
    if resposta.status_code >= 500:
        raise HTTPException(503, f"Serviço de {servico} indisponível. Tente novamente em instantes.")
    try:
        dados = resposta.json()
    except ValueError as erro:
        raise HTTPException(503, f"Resposta inválida do serviço de {servico}.") from erro
    if resposta.is_error:
        raise HTTPException(resposta.status_code, dados.get("detail", "Não foi possível concluir a solicitação."))
    return dados
