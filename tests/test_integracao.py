from datetime import timedelta

from app import db
from app.models import Usuario, agora_utc
from app.services.auth import MAX_FALHAS
from tests.conftest import CPF_VALIDO, entrar

GENERICA = "E-mail ou senha incorretos."


def test_rotas_protegidas_redirecionam_para_login(client):
    for rota in ("/", "/funcionarios/", "/folha/lancar", "/folha/resumo"):
        resp = client.get(rota)
        assert resp.status_code == 302 and "/login" in resp.headers["Location"]


def test_login_valido_abre_o_menu(client, diretora):
    resp = entrar(client, diretora.email)
    assert resp.status_code == 200 and "Folha de pagamento" in resp.get_data(as_text=True)


def test_login_invalido_usa_mensagem_generica_igual(client, diretora):
    errada = entrar(client, diretora.email, "senha-errada").get_data(as_text=True)
    inexistente = entrar(client, "ninguem@teste.example", "x").get_data(as_text=True)
    assert GENERICA in errada and GENERICA in inexistente


def test_bloqueio_apos_cinco_falhas_mesmo_com_senha_correta(client, diretora):
    for _ in range(MAX_FALHAS):
        entrar(client, diretora.email, "errada")
    assert GENERICA in entrar(client, diretora.email).get_data(as_text=True)
    usuario = db.session.get(Usuario, diretora.id)
    usuario.bloqueado_ate = agora_utc() - timedelta(minutes=1)
    db.session.commit()
    assert "Folha de pagamento" in entrar(client, diretora.email).get_data(as_text=True)


def test_senha_fica_somente_como_hash(diretora):
    assert diretora.senha_hash.startswith("scrypt:")
    assert "senha-de-teste-123" not in diretora.senha_hash


def test_logout_encerra_a_sessao(client, diretora):
    entrar(client, diretora.email)
    client.post("/sair")
    assert client.get("/funcionarios/").status_code == 302


def test_auxiliar_recebe_403_nas_rotas_da_folha(client, auxiliar):
    entrar(client, auxiliar.email)
    assert client.get("/folha/lancar").status_code == 403
    assert client.get("/folha/resumo").status_code == 403
    assert client.post("/folha/fechar", data={"mes": "2026-11"}).status_code == 403
    assert client.get("/funcionarios/novo").status_code == 403
    assert client.get("/funcionarios/").status_code == 200


def test_fluxo_lancar_folha_e_conferir_resumo(client, diretora, funcionario):
    entrar(client, diretora.email)
    resp = client.post(
        "/folha/lancar",
        data={"mes": "2026-11", "funcionario": funcionario.id, "carga_horaria": "80",
              "proventos": "3.000,00", "descontos": "450,00"},
        follow_redirects=True,
    )
    texto = resp.get_data(as_text=True)
    assert "Lançamento salvo" in texto and "R$ 2.550,00" in texto
    resumo = client.get("/folha/resumo?mes=2026-11").get_data(as_text=True)
    assert "Aberto" in resumo and "Professor Exemplo 1" in resumo and "R$ 2.550,00" in resumo


def test_valor_invalido_mostra_mensagem_com_campo_e_correcao(client, diretora, funcionario):
    entrar(client, diretora.email)
    resp = client.post(
        "/folha/lancar",
        data={"mes": "2026-11", "funcionario": funcionario.id, "proventos": "abc", "descontos": "0"},
    )
    assert "Proventos: informe um valor numérico maior ou igual a zero." in resp.get_data(as_text=True)


def test_fechamento_bloqueia_alteracao(client, diretora, funcionario):
    entrar(client, diretora.email)
    dados = {"mes": "2026-11", "funcionario": funcionario.id, "proventos": "1000,00", "descontos": "0"}
    client.post("/folha/lancar", data=dados)
    assert "não será possível alterar" in client.get("/folha/fechar?mes=2026-11").get_data(as_text=True)
    resp = client.post("/folha/fechar", data={"mes": "2026-11"}, follow_redirects=True)
    assert "Fechado" in resp.get_data(as_text=True)
    outra = client.post("/folha/lancar", data=dados)
    assert "Mês fechado: não é possível alterar." in outra.get_data(as_text=True)


def test_cadastro_rejeita_cpf_invalido_e_duplicado(client, diretora, funcionario):
    entrar(client, diretora.email)
    base = {"nome_completo": "Outra Pessoa", "cargo": "Auxiliar", "tipo_vinculo": "apoio",
            "tipo_remuneracao": "mensal", "valor_base": "1.800,00", "data_admissao": "2025-01-10"}
    assert "CPF: informe 11 dígitos válidos." in client.post("/funcionarios/novo", data={**base, "cpf": "123"}).get_data(as_text=True)
    assert "já existe" in client.post("/funcionarios/novo", data={**base, "cpf": CPF_VALIDO}).get_data(as_text=True)


def test_xss_no_nome_e_exibido_como_texto(client, diretora):
    entrar(client, diretora.email)
    client.post("/funcionarios/novo", data={
        "nome_completo": "<script>alert(1)</script>", "cpf": "111.444.777-35", "cargo": "Professor",
        "tipo_vinculo": "professor", "tipo_remuneracao": "mensal", "valor_base": "1000,00", "data_admissao": "2025-01-10"})
    texto = client.get("/funcionarios/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in texto and "&lt;script&gt;" in texto


def test_busca_com_tentativa_de_injecao_de_sql_nao_quebra(client, diretora, funcionario):
    entrar(client, diretora.email)
    resp = client.get("/funcionarios/?q=%27+OR+%271%27%3D%271")
    assert resp.status_code == 200 and "Nenhum funcionário encontrado." in resp.get_data(as_text=True)
    assert "Professor Exemplo 1" in client.get("/funcionarios/?q=exemplo").get_data(as_text=True)


def test_cabecalho_csp_presente(client):
    assert "default-src 'self'" in client.get("/login").headers["Content-Security-Policy"]
