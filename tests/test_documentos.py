from datetime import date

from app import db
from app.models import DocumentoGerado, Funcionario, RegistroAuditoria
from app.services import documentos as svc
from tests.conftest import entrar


def test_montar_pdf_devolve_um_pdf_valido():
    pdf = svc.montar_pdf("Título", ["Parágrafo de teste."])
    assert pdf.startswith(b"%PDF") and b"%%EOF" in pdf[-20:]


def test_montar_pdf_escapa_marcacao_digitada_pelo_usuario():
    pdf = svc.montar_pdf("Título", ["Nome <b>perigoso</b> & <para>"])
    assert pdf.startswith(b"%PDF")
    # o "<" foi desenhado como caractere de texto (o ReportLab quebra por palavras), não virou tag de negrito
    assert b"(Nome <)" in pdf


def test_gerar_documento_registra_emissao_e_auditoria(diretora, funcionario):
    pdf = svc.gerar_documento(funcionario, "declaracao_vinculo", diretora, hoje=date(2026, 12, 7))
    assert pdf.startswith(b"%PDF") and b"529.982.247-25" in pdf and b"Professor Exemplo 1" in pdf
    assert DocumentoGerado.query.count() == 1
    assert RegistroAuditoria.query.filter_by(acao="gerar_documento").count() == 1


def test_tipo_invalido_e_funcionario_inativo_sao_rejeitados(diretora, funcionario):
    import pytest

    with pytest.raises(svc.DocumentoInvalidoError):
        svc.gerar_documento(funcionario, "contrato_inexistente", diretora)
    funcionario.status = "inativo"
    db.session.commit()
    with pytest.raises(svc.DocumentoInvalidoError):
        svc.gerar_documento(funcionario, "declaracao_vinculo", diretora)
    assert DocumentoGerado.query.count() == 0


def test_rota_exige_login(client):
    assert client.get("/documentos/").status_code == 302
    assert client.post("/documentos/gerar", data={"funcionario": 1, "tipo": "declaracao_vinculo"}).status_code == 302


def test_rota_gera_pdf_para_diretora_e_auxiliar(client, diretora, auxiliar, funcionario):
    for usuario in (diretora, auxiliar):
        client.post("/sair")
        entrar(client, usuario.email)
        resp = client.post("/documentos/gerar", data={"funcionario": funcionario.id, "tipo": "declaracao_vinculo"})
        assert resp.status_code == 200 and resp.mimetype == "application/pdf" and resp.data.startswith(b"%PDF")
        assert "attachment" in resp.headers["Content-Disposition"]
    assert DocumentoGerado.query.count() == 2


def test_rota_trata_funcionario_inexistente_e_tipo_invalido(client, diretora, funcionario):
    entrar(client, diretora.email)
    assert client.post("/documentos/gerar", data={"funcionario": 9999, "tipo": "declaracao_vinculo"}).status_code == 404
    resp = client.post("/documentos/gerar", data={"funcionario": funcionario.id, "tipo": "x"}, follow_redirects=True)
    assert "Tipo de documento inválido." in resp.get_data(as_text=True)
