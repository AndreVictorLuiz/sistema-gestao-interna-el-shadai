from datetime import date
from decimal import Decimal

import pytest

from app import db
from app.models import FolhaPagamento, RegistroAuditoria
from app.services import folha as svc

MES = date(2026, 11, 1)


def test_calcular_liquido_e_proventos_menos_descontos():
    assert svc.calcular_liquido(Decimal("3000.00"), Decimal("450.00")) == Decimal("2550.00")


def test_calcular_liquido_rejeita_valores_negativos():
    with pytest.raises(svc.RegraDeNegocioError):
        svc.calcular_liquido(Decimal("-1"), Decimal("0"))


def test_calcular_liquido_rejeita_liquido_negativo():
    with pytest.raises(svc.RegraDeNegocioError):
        svc.calcular_liquido(Decimal("100"), Decimal("200"))


def test_lancar_folha_grava_folha_e_auditoria(diretora, funcionario):
    folha = svc.lancar_folha(funcionario, MES, Decimal("3000"), Decimal("450"), Decimal("80"), diretora)
    assert folha.valor_liquido == Decimal("2550.00")
    assert RegistroAuditoria.query.filter_by(acao="lancar_folha").count() == 1


def test_lancar_folha_duplicada_e_rejeitada(diretora, funcionario):
    svc.lancar_folha(funcionario, MES, Decimal("3000"), Decimal("0"), None, diretora)
    with pytest.raises(svc.RegraDeNegocioError):
        svc.lancar_folha(funcionario, date(2026, 11, 15), Decimal("1"), Decimal("0"), None, diretora)
    assert FolhaPagamento.query.count() == 1


def test_funcionario_inativo_nao_recebe_lancamento(diretora, funcionario):
    funcionario.status = "inativo"
    db.session.commit()
    with pytest.raises(svc.RegraDeNegocioError):
        svc.lancar_folha(funcionario, MES, Decimal("1000"), Decimal("0"), None, diretora)


def test_auxiliar_nao_lanca_folha(auxiliar, funcionario):
    with pytest.raises(svc.PermissaoNegadaError):
        svc.lancar_folha(funcionario, MES, Decimal("1000"), Decimal("0"), None, auxiliar)


def test_fechar_mes_bloqueia_novos_lancamentos(diretora, funcionario):
    svc.lancar_folha(funcionario, MES, Decimal("3000"), Decimal("450"), None, diretora)
    assert svc.fechar_mes(MES, diretora) == 1
    assert svc.mes_fechado(MES)
    with pytest.raises(svc.RegraDeNegocioError, match="Mês fechado"):
        svc.lancar_folha(funcionario, MES, Decimal("1"), Decimal("0"), None, diretora)


def test_fechar_mes_sem_folhas_e_fechar_duas_vezes(diretora, funcionario):
    with pytest.raises(svc.RegraDeNegocioError):
        svc.fechar_mes(MES, diretora)
    svc.lancar_folha(funcionario, MES, Decimal("1000"), Decimal("0"), None, diretora)
    svc.fechar_mes(MES, diretora)
    with pytest.raises(svc.RegraDeNegocioError):
        svc.fechar_mes(MES, diretora)


def test_auxiliar_nao_fecha_mes(diretora, auxiliar, funcionario):
    svc.lancar_folha(funcionario, MES, Decimal("1000"), Decimal("0"), None, diretora)
    with pytest.raises(svc.PermissaoNegadaError):
        svc.fechar_mes(MES, auxiliar)


def test_resumo_soma_totais(diretora, funcionario):
    svc.lancar_folha(funcionario, MES, Decimal("3000"), Decimal("450"), None, diretora)
    folhas, totais, fechado = svc.resumo_mes(MES)
    assert len(folhas) == 1 and not fechado
    assert totais["liquido"] == Decimal("2550.00")
