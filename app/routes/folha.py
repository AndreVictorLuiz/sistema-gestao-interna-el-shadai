from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField

from app import db
from app.models import Funcionario
from app.security import perfil_requerido
from app.services import folha as servico
from app.utils import parse_valor

bp = Blueprint("folha", __name__, url_prefix="/folha")


class LancamentoForm(FlaskForm):
    mes = StringField("Mês de referência", render_kw={"type": "month"})
    funcionario = SelectField("Funcionário", coerce=int)
    carga_horaria = StringField("Carga horária (horas)")
    proventos = StringField("Proventos (R$)")
    descontos = StringField("Descontos (R$)")


def _mes(texto):
    try:
        ano, mes = (texto or "").split("-")
        return date(int(ano), int(mes), 1)
    except (ValueError, TypeError):
        return None


def _valor(texto, rotulo, chave, erros):
    try:
        valor = parse_valor(texto)
        if valor < 0:
            raise ValueError
        return valor
    except ValueError:
        erros[chave] = f"{rotulo}: informe um valor numérico maior ou igual a zero."
        return None


@bp.route("/lancar", methods=["GET", "POST"])
@perfil_requerido("diretora")
def lancar():
    form = LancamentoForm()
    ativos = Funcionario.query.filter_by(status="ativo").order_by(Funcionario.nome_completo).all()
    form.funcionario.choices = [(f.id, f"{f.nome_completo} – {f.cargo}") for f in ativos]
    if request.method == "GET":
        form.mes.data = date.today().strftime("%Y-%m")
    erros, liquido = {}, None
    if request.method == "POST" and form.validate_on_submit():
        mes = _mes(form.mes.data)
        if mes is None:
            erros["mes"] = "Mês de referência: informe um mês válido."
        proventos = _valor(form.proventos.data, "Proventos", "proventos", erros)
        descontos = _valor(form.descontos.data or "0", "Descontos", "descontos", erros)
        carga = None
        if (form.carga_horaria.data or "").strip():
            carga = _valor(form.carga_horaria.data, "Carga horária", "carga_horaria", erros)
        if not erros:
            funcionario = db.session.get(Funcionario, form.funcionario.data)
            try:
                folha = servico.lancar_folha(funcionario, mes, proventos, descontos, carga, current_user)
                flash(f"Lançamento salvo. Valor líquido: R$ {folha.valor_liquido:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), "ok")
                return redirect(url_for("folha.lancar"))
            except servico.RegraDeNegocioError as exc:
                erros["geral"] = str(exc)
    elif request.method == "POST":
        erros["geral"] = "Confira os campos e tente novamente."
    return render_template("lancar.html", form=form, erros=erros, liquido=liquido)


@bp.route("/resumo")
@perfil_requerido("diretora")
def resumo():
    mes = _mes(request.args.get("mes")) or date.today().replace(day=1)
    folhas, totais, fechado = servico.resumo_mes(mes)
    return render_template(
        "resumo.html", folhas=folhas, totais=totais, fechado=fechado, mes=mes, mes_texto=mes.strftime("%Y-%m")
    )


@bp.route("/fechar", methods=["GET", "POST"])
@perfil_requerido("diretora")
def fechar():
    mes = _mes(request.values.get("mes"))
    if mes is None:
        return redirect(url_for("folha.resumo"))
    if request.method == "POST":
        try:
            servico.fechar_mes(mes, current_user)
            flash("Mês fechado. Não é possível alterar as folhas deste período.", "ok")
        except servico.RegraDeNegocioError as exc:
            flash(str(exc), "err")
        return redirect(url_for("folha.resumo", mes=mes.strftime("%Y-%m")))
    return render_template("fechar.html", mes=mes, mes_texto=mes.strftime("%Y-%m"))
