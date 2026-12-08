"""Sistema de Gestão Interna - Colégio El Shadai (MVP)."""
import importlib
import importlib.util
import os
from datetime import timedelta

import click
from flask import Flask, render_template
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

MODULOS_DE_ROTAS = ("auth", "funcionarios", "folha", "documentos")


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "somente-desenvolvimento"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///gestao.db"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Entre para continuar."

    from . import models  # noqa: F401  (registra as tabelas)
    from .utils import formatar_brl, mascarar_cpf

    app.jinja_env.filters["brl"] = formatar_brl
    app.jinja_env.filters["cpf_mascarado"] = mascarar_cpf

    for nome in MODULOS_DE_ROTAS:
        if importlib.util.find_spec(f"app.routes.{nome}"):
            modulo = importlib.import_module(f"app.routes.{nome}")
            app.register_blueprint(modulo.bp)

    @app.after_request
    def cabecalhos_de_seguranca(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
        )
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    def erro(codigo, mensagem):
        return render_template("erro.html", codigo=codigo, mensagem=mensagem), codigo

    @app.errorhandler(403)
    def _403(_):
        return erro(403, "Você não tem permissão para esta ação.")

    @app.errorhandler(404)
    def _404(_):
        return erro(404, "Página não encontrada.")

    @app.errorhandler(CSRFError)
    def _csrf(_):
        return erro(400, "Sessão do formulário expirada. Volte e tente novamente.")

    @app.errorhandler(500)
    def _500(_):
        return erro(500, "Não foi possível concluir a operação.")

    with app.app_context():
        db.create_all()

    @app.cli.command("create-user")
    @click.argument("email")
    @click.argument("nome")
    @click.option("--perfil", type=click.Choice(["diretora", "auxiliar"]), default="diretora")
    @click.password_option(confirmation_prompt=True)
    def create_user(email, nome, perfil, password):
        """Cria um usuário (a senha é pedida no terminal e guardada só como hash)."""
        usuario = models.Usuario(nome=nome, email=email.strip().lower(), perfil=perfil)
        usuario.definir_senha(password)
        db.session.add(usuario)
        db.session.commit()
        click.echo(f"Usuário {email} criado com perfil {perfil}.")

    return app
