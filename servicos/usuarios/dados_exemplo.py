import os

from servicos.usuarios import servico
from servicos.usuarios.esquemas import UsuarioCriar


def carregar(db):
    if servico.listar(db):
        return
    for nome, email, perfil in (
        ("Admin TI", "admin@empresa.com", "admin"),
        ("Ana Souza", "ana@empresa.com", "solicitante"),
        ("Bruno Lima", "bruno@empresa.com", "solicitante"),
        ("Carla Dias", "carla@empresa.com", "tecnico"),
        ("Diego Rocha", "diego@empresa.com", "tecnico"),
    ):
        servico.criar(db, UsuarioCriar(nome=nome, email=email, perfil=perfil, senha=os.getenv("SENHA_EXEMPLO", "Helpdesk2026")))
