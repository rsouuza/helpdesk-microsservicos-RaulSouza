from comum.aplicacao import criar_aplicacao
from servicos.chamados import eventos, rotas
from servicos.chamados.banco import Base


def criar_app(database_url=None):
    app = criar_aplicacao("chamados", Base, rotina=eventos.executar, database_url=database_url)
    app.include_router(rotas.router)
    return app


app = criar_app()
