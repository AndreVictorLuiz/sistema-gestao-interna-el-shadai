from datetime import date

import pytest

from app import create_app, db
from app.models import Funcionario, Usuario

CPF_VALIDO = "52998224725"


@pytest.fixture()
def app():
    app = create_app(
        {"TESTING": True, "WTF_CSRF_ENABLED": False, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "SECRET_KEY": "teste"}
    )
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def _usuario(email, perfil):
    u = Usuario(nome=perfil.capitalize() + " Teste", email=email, perfil=perfil)
    u.definir_senha("senha-de-teste-123")
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture()
def diretora(app):
    return _usuario("diretora@teste.example", "diretora")


@pytest.fixture()
def auxiliar(app):
    return _usuario("auxiliar@teste.example", "auxiliar")


@pytest.fixture()
def funcionario(app):
    f = Funcionario(
        nome_completo="Professor Exemplo 1", cpf=CPF_VALIDO, cargo="Professor", tipo_vinculo="professor",
        tipo_remuneracao="mensal", valor_base=3000, data_admissao=date(2024, 2, 1),
    )
    db.session.add(f)
    db.session.commit()
    return f


def entrar(client, email, senha="senha-de-teste-123"):
    return client.post("/login", data={"email": email, "senha": senha}, follow_redirects=True)
