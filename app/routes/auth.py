from flask import Blueprint, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField

from app.services.auth import autenticar

bp = Blueprint("auth", __name__)
MENSAGEM_LOGIN = "E-mail ou senha incorretos."


class LoginForm(FlaskForm):
    email = StringField("E-mail")
    senha = PasswordField("Senha")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.menu"))
    form = LoginForm()
    erro = None
    if form.validate_on_submit():
        usuario = autenticar(form.email.data, form.senha.data)
        if usuario:
            login_user(usuario)
            session.permanent = True
            return redirect(url_for("auth.menu"))
        erro = MENSAGEM_LOGIN
    elif request.method == "POST":
        erro = MENSAGEM_LOGIN
    return render_template("login.html", form=form, erro=erro)


@bp.route("/")
@login_required
def menu():
    return render_template("menu.html")


@bp.route("/sair", methods=["POST"])
@login_required
def sair():
    logout_user()
    session.clear()
    return redirect(url_for("auth.login"))
