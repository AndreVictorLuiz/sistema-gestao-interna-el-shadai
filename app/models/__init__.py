from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, login_manager


def agora_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuario"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False, unique=True)
    senha_hash = db.Column(db.String(256), nullable=False)
    perfil = db.Column(db.String(20), nullable=False)  # diretora | auxiliar
    ativo = db.Column(db.Boolean, nullable=False, default=True)
    tentativas_falhas = db.Column(db.Integer, nullable=False, default=0)
    bloqueado_ate = db.Column(db.DateTime, nullable=True)
    criado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)

    def definir_senha(self, senha):
        # scrypt com salt aleatório; a senha original nunca é guardada
        self.senha_hash = generate_password_hash(senha, method="scrypt")

    def conferir_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)


class Funcionario(db.Model):
    __tablename__ = "funcionario"
    id = db.Column(db.Integer, primary_key=True)
    nome_completo = db.Column(db.String(160), nullable=False)
    cpf = db.Column(db.String(11), nullable=False, unique=True)
    cargo = db.Column(db.String(80), nullable=False)
    tipo_vinculo = db.Column(db.String(20), nullable=False)  # professor | administrativo | apoio
    tipo_remuneracao = db.Column(db.String(20), nullable=False)  # mensal | por_hora
    valor_base = db.Column(db.Numeric(10, 2), nullable=False)
    data_admissao = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(10), nullable=False, default="ativo")

    folhas = db.relationship("FolhaPagamento", back_populates="funcionario")


class FolhaPagamento(db.Model):
    __tablename__ = "folha_pagamento"
    __table_args__ = (UniqueConstraint("funcionario_id", "mes_referencia", name="uq_folha_func_mes"),)
    id = db.Column(db.Integer, primary_key=True)
    funcionario_id = db.Column(db.Integer, db.ForeignKey("funcionario.id"), nullable=False)
    mes_referencia = db.Column(db.Date, nullable=False)  # sempre o dia 1
    carga_horaria = db.Column(db.Numeric(6, 2), nullable=True)
    proventos = db.Column(db.Numeric(10, 2), nullable=False)
    descontos = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    valor_liquido = db.Column(db.Numeric(10, 2), nullable=False)
    fechada = db.Column(db.Boolean, nullable=False, default=False)
    criado_por = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    criado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)

    funcionario = db.relationship("Funcionario", back_populates="folhas")


class DocumentoGerado(db.Model):
    """Registro de cada documento emitido (somente inserção)."""

    __tablename__ = "documento_gerado"
    id = db.Column(db.Integer, primary_key=True)
    funcionario_id = db.Column(db.Integer, db.ForeignKey("funcionario.id"), nullable=False)
    tipo = db.Column(db.String(40), nullable=False)
    gerado_por = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    gerado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)


class RegistroAuditoria(db.Model):
    """Somente inserção: quem fez o quê e quando. Nunca guarda senha, CPF ou valores."""

    __tablename__ = "registro_auditoria"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    acao = db.Column(db.String(40), nullable=False)
    entidade = db.Column(db.String(40))
    id_entidade = db.Column(db.Integer)
    data_hora = db.Column(db.DateTime, nullable=False, default=agora_utc)
    detalhe = db.Column(db.String(200))


@login_manager.user_loader
def carregar_usuario(user_id):
    usuario = db.session.get(Usuario, int(user_id))
    return usuario if usuario and usuario.ativo else None
