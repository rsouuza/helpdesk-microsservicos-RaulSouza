from comum.aplicacao import criar_aplicacao
from servicos.notificacoes import consumidor, rotas
from servicos.notificacoes.banco import Base


def criar_app(database_url=None):
    app = criar_aplicacao("notificacoes", Base, rotina=consumidor.executar, database_url=database_url)
    app.include_router(rotas.router)
    return app


app = criar_app()
