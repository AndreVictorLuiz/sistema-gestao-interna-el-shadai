from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from flask_wtf import FlaskForm
from sqlalchemy import or_
from wtforms import DateField, SelectField, StringField

from app import db
from app.models import Funcionario
from app.security import perfil_requerido
from app.services.auditoria import registrar_auditoria
from app.utils import cpf_valido, parse_valor, somente_digitos

bp = Blueprint("funcionarios", __name__, url_prefix="/funcionarios")


class FuncionarioForm(FlaskForm):
    nome_completo = StringField("Nome completo")
    cpf = StringField("CPF")
    cargo = StringField("Cargo")
    tipo_vinculo = SelectField(
        "Tipo de vínculo",
        choices=[("professor", "Professor"), ("administrativo", "Administrativo"), ("apoio", "Apoio")],
    )
    tipo_remuneracao = SelectField(
        "Tipo de remuneração", choices=[("mensal", "Mensal"), ("por_hora", "Por hora")]
    )
    valor_base = StringField("Valor base (R$)")
    data_admissao = DateField("Data de admissão", format="%Y-%m-%d", validators=[])


@bp.route("/")
@login_required
def lista():
    termo = request.args.get("q", "").strip()
    consulta = Funcionario.query
    if termo:
        filtro = Funcionario.nome_completo.icontains(termo, autoescape=True)
        digitos = somente_digitos(termo)
        if digitos:
            filtro = or_(filtro, Funcionario.cpf.contains(digitos, autoescape=True))
        consulta = consulta.filter(filtro)
    funcionarios = consulta.order_by(Funcionario.nome_completo).all()
    return render_template("funcionarios.html", funcionarios=funcionarios, termo=termo)


def _validar(form):
    erros = {}
    if not (form.nome_completo.data or "").strip():
        erros["nome_completo"] = "Nome completo: informe o nome."
    if not (form.cargo.data or "").strip():
        erros["cargo"] = "Cargo: informe o cargo."
    cpf = somente_digitos(form.cpf.data)
    if not cpf_valido(cpf):
        erros["cpf"] = "CPF: informe 11 dígitos válidos."
    elif Funcionario.query.filter_by(cpf=cpf).first():
        erros["cpf"] = "CPF: já existe um funcionário com este CPF."
    valor = None
    try:
        valor = parse_valor(form.valor_base.data)
        if valor < 0:
            raise ValueError
    except ValueError:
        erros["valor_base"] = "Valor base: informe um valor numérico maior ou igual a zero."
    if not form.data_admissao.data:
        erros["data_admissao"] = "Data de admissão: informe uma data válida."
    return erros, cpf, valor


@bp.route("/novo", methods=["GET", "POST"])
@perfil_requerido("diretora")
def novo():
    form = FuncionarioForm()
    erros = {}
    if request.method == "POST" and form.validate():
        erros, cpf, valor = _validar(form)
        if not erros:
            func = Funcionario(
                nome_completo=form.nome_completo.data.strip(),
                cpf=cpf,
                cargo=form.cargo.data.strip(),
                tipo_vinculo=form.tipo_vinculo.data,
                tipo_remuneracao=form.tipo_remuneracao.data,
                valor_base=valor,
                data_admissao=form.data_admissao.data,
            )
            db.session.add(func)
            db.session.flush()
            from flask_login import current_user

            registrar_auditoria(current_user.id, "cadastrar_funcionario", "funcionario", func.id)
            db.session.commit()
            flash("Funcionário cadastrado.", "ok")
            return redirect(url_for("funcionarios.lista"))
    elif request.method == "POST":
        erros["geral"] = "Confira os campos e tente novamente."
    return render_template("funcionario_form.html", form=form, erros=erros, hoje=date.today())
