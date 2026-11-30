from comum.aplicacao import criar_aplicacao
from servicos.inventario import rotas
from servicos.inventario.banco import Base
from servicos.inventario.dados_exemplo import carregar


def criar_app(database_url=None):
    app = criar_aplicacao("inventario", Base, carregar=carregar, database_url=database_url)
    app.include_router(rotas.router)
    return app


app = criar_app()
