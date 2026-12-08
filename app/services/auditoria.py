from app import db
from app.models import RegistroAuditoria


def registrar_auditoria(usuario_id, acao, entidade=None, id_entidade=None, detalhe=None):
    """Adiciona o registro à sessão; quem chama faz o commit (mesma transação da ação)."""
    db.session.add(
        RegistroAuditoria(
            usuario_id=usuario_id, acao=acao, entidade=entidade, id_entidade=id_entidade, detalhe=detalhe
        )
    )
