from comum.aplicacao import criar_aplicacao
from comum.auth import usuario_atual
from servicos.usuarios import auth, rotas
from servicos.usuarios.autenticacao import usuario_local
from servicos.usuarios.banco import Base
from servicos.usuarios.dados_exemplo import carregar


def criar_app(database_url=None):
    app = criar_aplicacao("usuarios", Base, carregar=carregar, database_url=database_url)
    app.dependency_overrides[usuario_atual] = usuario_local
    app.include_router(auth.router)
    app.include_router(rotas.router)
    return app


app = criar_app()
