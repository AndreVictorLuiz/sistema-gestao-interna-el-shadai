from io import BytesIO

from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from app import db
from app.models import Funcionario
from app.services import documentos as servico

bp = Blueprint("documentos", __name__, url_prefix="/documentos")


@bp.route("/")
@login_required
def lista():
    ativos = Funcionario.query.filter_by(status="ativo").order_by(Funcionario.nome_completo).all()
    return render_template("documentos.html", funcionarios=ativos, tipos=servico.TIPOS)


@bp.route("/gerar", methods=["POST"])
@login_required
def gerar():
    funcionario = db.session.get(Funcionario, request.form.get("funcionario", type=int) or 0)
    if funcionario is None:
        abort(404)
    try:
        pdf = servico.gerar_documento(funcionario, request.form.get("tipo", ""), current_user)
    except servico.DocumentoInvalidoError as exc:
        flash(str(exc), "err")
        return redirect(url_for("documentos.lista"))
    # nome do arquivo montado só com o id: nada digitado pelo usuário entra no cabeçalho HTTP
    return send_file(
        BytesIO(pdf), mimetype="application/pdf", as_attachment=True,
        download_name=f"declaracao-vinculo-{funcionario.id}.pdf",
    )
