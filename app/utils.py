from decimal import Decimal, InvalidOperation


def somente_digitos(texto):
    return "".join(c for c in (texto or "") if c.isdigit())


def cpf_valido(cpf):
    d = somente_digitos(cpf)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10) % 11 % 10 != int(d[n]):
            return False
    return True


def mascarar_cpf(cpf):
    d = somente_digitos(cpf)
    return f"***.***.***-{d[-2:]}" if len(d) == 11 else "***"


def parse_valor(texto):
    """Converte '3.000,00' (formato brasileiro) em Decimal. Levanta ValueError se inválido."""
    t = (texto or "").replace("R$", "").strip()
    if not t:
        raise ValueError("vazio")
    t = t.replace(".", "").replace(",", ".")
    try:
        valor = Decimal(t)
    except InvalidOperation as exc:
        raise ValueError("não numérico") from exc
    if not valor.is_finite():
        raise ValueError("não finito")
    return valor.quantize(Decimal("0.01"))


def formatar_brl(valor):
    if valor is None:
        return "—"
    s = f"{Decimal(valor):,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")
