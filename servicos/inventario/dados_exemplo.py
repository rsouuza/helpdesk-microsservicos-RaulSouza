from servicos.inventario import servico
from servicos.inventario.esquemas import AtivoCriar


def carregar(db):
    if servico.listar(db):
        return
    for patrimonio, tipo, descricao, setor in (
        ("PAT-0001", "computador", "Desktop Dell OptiPlex", "Financeiro"),
        ("PAT-0002", "impressora", "Impressora HP LaserJet", "RH"),
        ("PAT-0003", "notebook", "Notebook Lenovo ThinkPad", "TI"),
    ):
        servico.criar(db, AtivoCriar(patrimonio=patrimonio, tipo=tipo, descricao=descricao, setor=setor))
