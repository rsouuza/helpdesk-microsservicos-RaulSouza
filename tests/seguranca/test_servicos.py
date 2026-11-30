import pytest

from servicos.usuarios.modelos import Usuario

ROTAS = [("usuarios", "/usuarios"), ("inventario", "/ativos"), ("chamados", "/chamados"), ("notificacoes", "/notificacoes")]


@pytest.mark.parametrize("nome,rota", ROTAS)
def test_servico_confere_token_diretamente(rede, nome, rota):
    cliente = rede["clientes"][nome]
    assert cliente.get(rota).status_code == 401
    assert cliente.get(rota, headers={"Authorization": "Bearer invalido"}).status_code == 401


@pytest.mark.parametrize("nome,rota", ROTAS)
def test_usuario_desativado_perde_acesso_em_todos_os_servicos(rede, contas, sessao, nome, rota):
    with sessao() as db:
        db.get(Usuario, contas["ana"]["id"]).ativo = False
        db.commit()
    resposta = rede["clientes"][nome].get(rota, headers=contas["ana"]["headers"])
    assert resposta.status_code == 401


def test_corpo_sem_content_length_tambem_tem_limite(cliente):
    partes = (b"x" * 4096 for _ in range(20))
    resposta = cliente.post("/auth/login", content=partes, headers={"Content-Type": "application/json"})
    assert resposta.status_code == 413
