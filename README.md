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

# cria o primeiro usuário (a senha é pedida no terminal; só o hash é guardado)
flask --app app create-user diretora@escola.example "Nome da Diretora" --perfil diretora

flask --app app run
```
Abra http://127.0.0.1:5000 e entre com o usuário criado.

Variáveis de ambiente (fora do código): `SECRET_KEY`, `DATABASE_URL` (padrão: SQLite local; em produção, PostgreSQL), `COOKIE_SECURE=1` (em produção com HTTPS).

## Testes e CI
```bash
pytest
```
Os testes cobrem o cálculo da folha, as regras (mês fechado, folha duplicada, perfil), a validação de CPF,
o login (inclusive bloqueio após 5 falhas), o controle de acesso por perfil e entradas maliciosas (XSS e SQL).
O GitHub Actions executa a suíte a cada push e Pull Request (`.github/workflows/ci.yml`).

## Requisitos implementados
| Requisito | Situação |
|---|---|
| RF01 login por perfil, sessão de 30 min | feito |
| RF02 cadastro de funcionário (CPF válido e único) | feito |
| RF03 busca por nome ou CPF | feito |
| RF04 lançar folha e calcular líquido | feito |
| RF05 histórico/resumo por mês | feito |
| RF06 fechar mês (só diretora) | feito |
| RF07 documentos padronizados em PDF (declaração de vínculo) | feito |
| RF08 relatório mensal em PDF | desejável, fora desta versão |

## Segurança
Senhas com hash scrypt (Werkzeug); CSRF em todos os formulários; consultas via SQLAlchemy (parametrizadas);
autoescape do Jinja2 contra XSS; cabeçalho Content-Security-Policy; autorização por perfil em cada rota;
erros genéricos ao usuário; CPF mascarado nas listagens; auditoria somente de inserção.

## Limitações conhecidas
Sem cálculo de encargos trabalhistas, integração bancária ou módulo de alunos (fora do escopo do MVP).
