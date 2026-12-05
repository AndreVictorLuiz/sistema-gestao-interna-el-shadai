# Sistema de Gestão Interna – Colégio El Shadai

MVP de uma aplicação web para a administração interna do Colégio El Shadai (Canavieiras, BA):
cálculo e fechamento mensal da folha de pagamento, cadastro centralizado de funcionários e,
como item desejável, documentos padronizados em PDF.

Projeto acadêmico (Análise e Desenvolvimento de Sistemas), ligado à **ODS 8 – Trabalho Decente e Crescimento Econômico**.
Todos os dados de exemplo são fictícios.

## Problema
Pagamentos de professores e funcionários calculados em planilhas, documentos administrativos sem padronização
e informações da equipe dispersas. Diagnóstico feito em entrevista com a direção em 17/10/2026.

## Tecnologias
Python 3.12 · Flask · SQLAlchemy · Flask-Login · Flask-WTF · ReportLab · pytest · SQLite (dev) / PostgreSQL (produção)

## Arquitetura
Monólito em camadas: rotas (apresentação) → serviços (regras de negócio) → modelos (persistência).

```
app/
  routes/     # rotas e formulários
  services/   # regras de negócio (cálculo da folha, fechamento)
  models/     # entidades e acesso ao banco
  templates/  # páginas HTML
tests/        # testes unitários e de integração
docs/prototipo/  # telas do protótipo (v0.1)
```

## Como executar (desenvolvimento)
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

## Requisitos
Funcionais: RF01 login · RF02 cadastro · RF03 busca · RF04 lançar folha · RF05 histórico · RF06 fechar mês · RF07/RF08 PDFs (desejáveis).
Segurança: senhas com hash scrypt, CSRF, consultas parametrizadas, autorização por perfil.

## Status
Em desenvolvimento. Protótipo v0.1 das três telas em `docs/prototipo/`.
