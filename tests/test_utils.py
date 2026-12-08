from decimal import Decimal

import pytest

from app.utils import cpf_valido, formatar_brl, mascarar_cpf, parse_valor


def test_cpf_valido_aceita_numero_correto_com_ou_sem_mascara():
    assert cpf_valido("52998224725")
    assert cpf_valido("529.982.247-25")


@pytest.mark.parametrize("cpf", ["", "123", "11111111111", "52998224726", "abcdefghijk"])
def test_cpf_invalido_e_rejeitado(cpf):
    assert not cpf_valido(cpf)


def test_mascarar_cpf_esconde_digitos():
    assert mascarar_cpf("52998224725") == "***.***.***-25"


def test_parse_valor_formato_brasileiro():
    assert parse_valor("3.000,00") == Decimal("3000.00")
    assert parse_valor("R$ 450,5") == Decimal("450.50")


@pytest.mark.parametrize("texto", ["abc", "", "   ", "NaN", "Infinity"])
def test_parse_valor_rejeita_entradas_invalidas(texto):
    with pytest.raises(ValueError):
        parse_valor(texto)


def test_formatar_brl():
    assert formatar_brl(Decimal("2550")) == "R$ 2.550,00"
