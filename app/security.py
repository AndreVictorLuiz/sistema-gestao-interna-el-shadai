from functools import wraps

from flask import abort
from flask_login import current_user

from app import login_manager


def perfil_requerido(*perfis):
    """Exige login e um dos perfis informados; nega por padrão."""

    def decorador(funcao):
        @wraps(funcao)
        def interna(*args, **kwargs):
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if current_user.perfil not in perfis:
                abort(403)
            return funcao(*args, **kwargs)

        return interna

    return decorador
