from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from servicos.chamados import repositorio
from servicos.chamados.esquemas import ChamadoCriar, ComentarioCriar
from servicos.chamados.modelos import Chamado, Comentario
from comum.erros import NaoEncontrado, RegraDeNegocio, SemPermissao
from servicos.chamados import clientes as inventario
from servicos.chamados import eventos as notificacoes
from servicos.chamados import clientes as usuarios
from comum.auth import UsuarioAutenticado as Usuario


HORAS_SLA = {"critica": 4, "alta": 8, "media": 24, "baixa": 72}


TRANSICOES = {
    "aberto": {"em_atendimento"},
    "em_atendimento": {"resolvido"},
    "resolvido": {"fechado", "em_atendimento"},
    "fechado": set(),
}

EQUIPE = ("tecnico", "admin")


def eh_equipe(usuario: Usuario) -> bool:
    return usuario.perfil in EQUIPE


def calcular_prazo(prioridade: str, inicio: datetime) -> datetime:
    return inicio + timedelta(hours=HORAS_SLA[prioridade])


def abrir(db: Session, dados: ChamadoCriar, usuario: Usuario) -> Chamado:
    if dados.ativo_id is not None:
        inventario.obter_ativo(usuario, dados.ativo_id)

    agora = datetime.now()
    chamado = repositorio.preparar(db, Chamado(
        **dados.model_dump(), solicitante_id=usuario.id, status="aberto", criado_em=agora,
        prazo_sla=calcular_prazo(dados.prioridade, agora),
    ))
    notificacoes.notificar(
        db, "ChamadoAberto", usuario.id,
        f"Seu chamado #{chamado.id} foi aberto. Prazo: {chamado.prazo_sla:%d/%m %H:%M}.",
    )
    db.commit()
    db.refresh(chamado)
    return chamado


def obter(db: Session, chamado_id: int, usuario: Usuario) -> Chamado:
    chamado = repositorio.buscar_por_id(db, chamado_id)

    if chamado is None or not (eh_equipe(usuario) or chamado.solicitante_id == usuario.id):
        raise NaoEncontrado(f"Chamado {chamado_id} não encontrado.")
    return chamado


def listar(db: Session, usuario: Usuario, status: str | None = None, tecnico_id: int | None = None) -> list[Chamado]:
    solicitante_id = None if eh_equipe(usuario) else usuario.id
    return repositorio.listar(db, status, tecnico_id, solicitante_id)


def atribuir(db: Session, chamado_id: int, tecnico_id: int, usuario: Usuario) -> Chamado:
    if not eh_equipe(usuario):
        raise SemPermissao("Só técnicos e administradores atribuem chamados.")
    chamado = obter(db, chamado_id, usuario)
    if chamado.status in ("resolvido", "fechado"):
        raise RegraDeNegocio("Não é possível atribuir um chamado resolvido ou fechado.")
    tecnico = usuarios.obter_tecnico(usuario, tecnico_id)
    chamado.tecnico_id = tecnico['id']
    if chamado.status == "aberto":
        chamado.status = "em_atendimento"
    repositorio.preparar(db, chamado)
    notificacoes.notificar(
        db, "ChamadoAtribuido", tecnico['id'], f"O chamado #{chamado.id} foi atribuído a você."
    )
    db.commit()
    db.refresh(chamado)
    return chamado


def mudar_status(db: Session, chamado_id: int, novo_status: str, usuario: Usuario) -> Chamado:
    chamado = obter(db, chamado_id, usuario)

    pode_solicitante = chamado.status == "resolvido" and novo_status in ("fechado", "em_atendimento")
    if not (eh_equipe(usuario) or pode_solicitante):
        raise SemPermissao("Você não pode mudar o status deste chamado.")
    if novo_status not in TRANSICOES[chamado.status]:
        raise RegraDeNegocio(f"Não é possível ir de '{chamado.status}' para '{novo_status}'.")
    if novo_status == "em_atendimento" and chamado.tecnico_id is None:
        raise RegraDeNegocio("Atribua um técnico antes de iniciar o atendimento.")
    chamado.status = novo_status
    repositorio.preparar(db, chamado)
    if novo_status == "resolvido":
        notificacoes.notificar(
            db, "ChamadoResolvido", chamado.solicitante_id,
            f"Seu chamado #{chamado.id} foi resolvido. Confirme se está tudo certo.",
        )
    db.commit()
    db.refresh(chamado)
    return chamado


def comentar(db: Session, chamado_id: int, dados: ComentarioCriar, usuario: Usuario) -> Comentario:
    chamado = obter(db, chamado_id, usuario)
    if chamado.status == "fechado":
        raise RegraDeNegocio("Chamados fechados não recebem comentários.")
    return repositorio.salvar_comentario(db, Comentario(
        chamado_id=chamado.id, autor_id=usuario.id, texto=dados.texto, criado_em=datetime.now()
    ))


def painel(db: Session, usuario: Usuario) -> dict:
    chamados = listar(db, usuario)
    agora = datetime.now()
    atrasados = sum(1 for c in chamados if c.status in ("aberto", "em_atendimento") and c.prazo_sla < agora)
    return {"total": len(chamados), "por_status": dict(Counter(c.status for c in chamados)), "atrasados": atrasados}
