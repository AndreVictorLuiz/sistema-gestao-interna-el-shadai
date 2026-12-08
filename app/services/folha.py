from datetime import date
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app import db
from app.models import FolhaPagamento
from app.services.auditoria import registrar_auditoria


class RegraDeNegocioError(Exception):
    """Violação de uma regra da folha (mensagem pronta para mostrar à usuária)."""


class PermissaoNegadaError(Exception):
    pass


def primeiro_dia(data):
    return date(data.year, data.month, 1)


def calcular_liquido(proventos, descontos):
    proventos, descontos = Decimal(proventos), Decimal(descontos)
    if proventos < 0 or descontos < 0:
        raise RegraDeNegocioError("Proventos e descontos não podem ser negativos.")
    liquido = proventos - descontos
    if liquido < 0:
        raise RegraDeNegocioError("O valor líquido não pode ser negativo: os descontos superam os proventos.")
    return liquido


def mes_fechado(mes):
    return FolhaPagamento.query.filter_by(mes_referencia=primeiro_dia(mes), fechada=True).first() is not None


def _exigir_diretora(usuario):
    if usuario.perfil != "diretora":
        raise PermissaoNegadaError("Apenas a diretora pode executar esta ação.")


def lancar_folha(funcionario, mes, proventos, descontos, carga_horaria, usuario):
    _exigir_diretora(usuario)
    mes = primeiro_dia(mes)
    if funcionario.status != "ativo":
        raise RegraDeNegocioError("Funcionário inativo não recebe novos lançamentos.")
    if mes_fechado(mes):
        raise RegraDeNegocioError("Mês fechado: não é possível alterar.")
    if FolhaPagamento.query.filter_by(funcionario_id=funcionario.id, mes_referencia=mes).first():
        raise RegraDeNegocioError("Já existe lançamento deste funcionário neste mês.")
    liquido = calcular_liquido(proventos, descontos)
    folha = FolhaPagamento(
        funcionario_id=funcionario.id,
        mes_referencia=mes,
        carga_horaria=carga_horaria,
        proventos=proventos,
        descontos=descontos,
        valor_liquido=liquido,
        criado_por=usuario.id,
    )
    db.session.add(folha)
    try:
        db.session.flush()
        registrar_auditoria(usuario.id, "lancar_folha", "folha_pagamento", folha.id)
        db.session.commit()  # folha e auditoria na mesma transação
    except IntegrityError as exc:
        db.session.rollback()
        raise RegraDeNegocioError("Já existe lançamento deste funcionário neste mês.") from exc
    return folha


def folhas_do_mes(mes):
    return (
        FolhaPagamento.query.filter_by(mes_referencia=primeiro_dia(mes))
        .join(FolhaPagamento.funcionario)
        .order_by(FolhaPagamento.id)
        .all()
    )


def resumo_mes(mes):
    folhas = folhas_do_mes(mes)
    totais = {
        "proventos": sum((f.proventos for f in folhas), Decimal("0")),
        "descontos": sum((f.descontos for f in folhas), Decimal("0")),
        "liquido": sum((f.valor_liquido for f in folhas), Decimal("0")),
    }
    return folhas, totais, bool(folhas) and all(f.fechada for f in folhas)


def fechar_mes(mes, usuario):
    _exigir_diretora(usuario)
    folhas = folhas_do_mes(mes)
    if not folhas:
        raise RegraDeNegocioError("Não há folhas lançadas neste mês.")
    if all(f.fechada for f in folhas):
        raise RegraDeNegocioError("Este mês já está fechado.")
    for folha in folhas:
        folha.fechada = True
    registrar_auditoria(usuario.id, "fechar_mes", "folha_pagamento", None, primeiro_dia(mes).strftime("%Y-%m"))
    db.session.commit()
    return len(folhas)
