from datetime import timedelta

from app import db
from app.models import Usuario, agora_utc
from app.services.auditoria import registrar_auditoria

MAX_FALHAS = 5
TEMPO_BLOQUEIO = timedelta(minutes=15)


def autenticar(email, senha, agora=None):
    """Devolve o usuário se as credenciais forem válidas; senão None (sem dizer o motivo)."""
    agora = agora or agora_utc()
    usuario = Usuario.query.filter_by(email=(email or "").strip().lower()).first()
    if usuario is None or not usuario.ativo:
        return None
    if usuario.bloqueado_ate and usuario.bloqueado_ate > agora:
        return None
    if usuario.conferir_senha(senha or ""):
        usuario.tentativas_falhas = 0
        usuario.bloqueado_ate = None
        registrar_auditoria(usuario.id, "login", "usuario", usuario.id)
        db.session.commit()
        return usuario
    usuario.tentativas_falhas += 1
    if usuario.tentativas_falhas >= MAX_FALHAS:
        usuario.bloqueado_ate = agora + TEMPO_BLOQUEIO
        usuario.tentativas_falhas = 0
    db.session.commit()
    return None
