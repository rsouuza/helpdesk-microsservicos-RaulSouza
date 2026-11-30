import logging
import os
from contextlib import asynccontextmanager
from threading import Event, Thread

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from comum.banco import criar_banco
from comum.config import DOCS_ATIVA, TIMEOUT_HTTP
from comum.erros import NaoEncontrado, RegraDeNegocio, SemPermissao
from comum.seguranca import CabecalhosDeSeguranca


def criar_aplicacao(nome, base, carregar=None, rotina=None, database_url=None):
    @asynccontextmanager
    async def ciclo(app):
        url = database_url or os.getenv("DATABASE_URL", f"sqlite:///./dados/{nome}.db")
        engine, Sessao = criar_banco(url)
        base.metadata.create_all(engine)
        app.state.engine = engine
        app.state.Sessao = Sessao
        app.state.http = httpx.Client(timeout=TIMEOUT_HTTP, trust_env=False)
        if carregar and os.getenv("DADOS_EXEMPLO", "1") == "1":
            with Sessao() as db:
                carregar(db)
        parada = Event()
        thread = None
        if rotina and os.getenv("EVENTOS_ATIVOS", "1") == "1":
            thread = Thread(target=rotina, args=(app, parada), daemon=True)
            thread.start()
        try:
            yield
        finally:
            parada.set()
            if thread:
                thread.join(timeout=5)
            app.state.http.close()
            engine.dispose()

    app = FastAPI(title=f"HelpDesk TI · {nome}", lifespan=ciclo,
                  docs_url="/docs" if DOCS_ATIVA else None, redoc_url=None,
                  openapi_url="/openapi.json" if DOCS_ATIVA else None)
    app.add_middleware(CabecalhosDeSeguranca)

    for erro, codigo in ((NaoEncontrado, 404), (RegraDeNegocio, 422), (SemPermissao, 403)):
        def tratar(request: Request, exc, status=codigo):
            return JSONResponse({"detail": str(exc)}, status_code=status)
        app.add_exception_handler(erro, tratar)

    @app.exception_handler(SQLAlchemyError)
    def erro_banco(request, exc):
        logging.getLogger(nome).error("Falha ao acessar o banco de dados.")
        return JSONResponse({"detail": "Não foi possível acessar os dados."}, status_code=503)

    @app.get("/saude", tags=["Saúde"])
    def saude():
        with app.state.Sessao() as db:
            db.execute(text("SELECT 1"))
        return {"servico": nome, "status": "ok"}

    return app
