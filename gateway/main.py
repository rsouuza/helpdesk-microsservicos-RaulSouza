import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.openapi.docs import get_swagger_ui_html

from comum.config import DOCS_ATIVA, TIMEOUT_HTTP, URLS
from comum.seguranca import CabecalhosDeSeguranca

WEB = Path(__file__).parent / "web"
ROTAS = {"auth": "usuarios", "usuarios": "usuarios", "ativos": "inventario", "chamados": "chamados", "notificacoes": "notificacoes"}
IGNORAR = {"host", "connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer", "transfer-encoding", "upgrade", "content-length", "content-encoding"}


def criar_app():
    @asynccontextmanager
    async def ciclo(app):
        app.state.http = httpx.AsyncClient(timeout=TIMEOUT_HTTP * 3 + 1, trust_env=False)
        yield
        await app.state.http.aclose()

    app = FastAPI(title="HelpDesk TI · Gateway", lifespan=ciclo, redoc_url=None,
                  docs_url=None, openapi_url=None)
    app.add_middleware(CabecalhosDeSeguranca)

    @app.get("/", include_in_schema=False)
    def tela():
        return FileResponse(WEB / "index.html")

    @app.get("/app.js", include_in_schema=False)
    def javascript():
        return FileResponse(WEB / "app.js")

    @app.get("/estilo.css", include_in_schema=False)
    def estilo():
        return FileResponse(WEB / "estilo.css")

    async def verificar(nome):
        try:
            resposta = await app.state.http.get(URLS[nome] + "/saude", timeout=TIMEOUT_HTTP)
            return nome, "ok" if resposta.status_code == 200 else "indisponivel"
        except httpx.RequestError:
            return nome, "indisponivel"

    @app.get("/saude", tags=["Saúde"])
    async def saude():
        servicos = dict(await asyncio.gather(*(verificar(nome) for nome in URLS)))
        return {"status": "ok" if all(s == "ok" for s in servicos.values()) else "degradado", "servicos": servicos}

    if DOCS_ATIVA:
        app.openapi_url = "/openapi.json"

        @app.get("/docs", include_in_schema=False)
        def swagger():
            return get_swagger_ui_html(openapi_url="/openapi.json", title="HelpDesk TI · API")

        @app.get("/openapi.json", include_in_schema=False)
        async def documentacao():
            esquema = {"openapi": "3.1.0", "info": {"title": "HelpDesk TI · Microsserviços", "version": "1.0.0"},
                       "paths": {}, "components": {"schemas": {}, "securitySchemes": {}}}
            respostas = await asyncio.gather(*(app.state.http.get(url + "/openapi.json", timeout=TIMEOUT_HTTP) for url in URLS.values()), return_exceptions=True)
            for resposta in respostas:
                if isinstance(resposta, Exception) or resposta.status_code != 200:
                    continue
                dados = resposta.json()
                esquema["paths"].update({p: v for p, v in dados["paths"].items() if p != "/saude"})
                for chave in ("schemas", "securitySchemes"):
                    esquema["components"][chave].update(dados.get("components", {}).get(chave, {}))
            return esquema

    @app.api_route("/{caminho:path}", methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS", "HEAD"], include_in_schema=False)
    async def encaminhar(caminho: str, request: Request):
        servico = ROTAS.get(caminho.split("/", 1)[0])
        if servico is None:
            raise HTTPException(404, "Rota não encontrada.")
        headers = {k: v for k, v in request.headers.items() if k.lower() not in IGNORAR and not k.lower().startswith("x-forwarded-")}
        try:
            resposta = await app.state.http.request(request.method, URLS[servico] + "/" + caminho,
                                                    params=request.query_params, headers=headers, content=await request.body())
        except httpx.RequestError as erro:
            raise HTTPException(503, f"Serviço de {servico} indisponível. Tente novamente em instantes.") from erro
        return Response(content=resposta.content, status_code=resposta.status_code,
                        headers={k: v for k, v in resposta.headers.items() if k.lower() not in IGNORAR})

    return app


app = criar_app()
