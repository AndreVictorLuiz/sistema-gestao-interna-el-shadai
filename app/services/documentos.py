from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app import db
from app.models import DocumentoGerado
from app.services.auditoria import registrar_auditoria

TIPOS = {"declaracao_vinculo": "Declaração de vínculo"}
PERFIS_PERMITIDOS = ("diretora", "auxiliar")


class DocumentoInvalidoError(Exception):
    """Tipo de documento desconhecido ou funcionário sem condição de receber o documento."""


def _formatar_cpf(cpf):
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def montar_pdf(titulo, paragrafos):
    """Função pura: recebe textos já prontos e devolve os bytes do PDF (sem banco nem sessão).

    Todo texto vindo do usuário é escapado, pois o Paragraph do ReportLab interpreta marcação.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=3 * cm, rightMargin=3 * cm, topMargin=3 * cm, bottomMargin=2.5 * cm,
        title=titulo, author="Colégio El Shadai", pageCompression=0,
    )
    estilos = getSampleStyleSheet()
    corpo = ParagraphStyle("corpo", parent=estilos["Normal"], fontSize=12, leading=20, spaceAfter=14)
    historia = [Paragraph(escape(titulo), estilos["Title"]), Spacer(1, 1 * cm)]
    historia += [Paragraph(escape(p), corpo) for p in paragrafos]
    doc.build(historia)
    return buffer.getvalue()


def gerar_documento(funcionario, tipo, usuario, hoje=None):
    if usuario.perfil not in PERFIS_PERMITIDOS:
        raise DocumentoInvalidoError("Perfil sem permissão para gerar documentos.")
    if tipo not in TIPOS:
        raise DocumentoInvalidoError("Tipo de documento inválido.")
    if funcionario.status != "ativo":
        raise DocumentoInvalidoError("Funcionário inativo: não é possível emitir a declaração.")
    hoje = hoje or date.today()
    admissao = funcionario.data_admissao.strftime("%d/%m/%Y")
    texto = (
        f"Declaramos, para os devidos fins, que {funcionario.nome_completo}, CPF {_formatar_cpf(funcionario.cpf)}, "
        f"exerce o cargo de {funcionario.cargo} no Colégio El Shadai, em Canavieiras (BA), desde {admissao}."
    )
    pdf = montar_pdf(TIPOS[tipo], [texto, f"Canavieiras (BA), {hoje.strftime('%d/%m/%Y')}.", "Direção do Colégio El Shadai"])
    registro = DocumentoGerado(funcionario_id=funcionario.id, tipo=tipo, gerado_por=usuario.id)
    db.session.add(registro)
    db.session.flush()
    registrar_auditoria(usuario.id, "gerar_documento", "documento_gerado", registro.id)
    db.session.commit()  # registro do documento e auditoria na mesma transação
    return pdf
