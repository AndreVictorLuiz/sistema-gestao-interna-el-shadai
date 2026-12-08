# Sequência de commits (rodar na raiz do repositório, depois de extrair o zip)

```bash
git add app/__init__.py app/models/__init__.py app/utils.py app/security.py app/templates/base.html app/templates/erro.html
git commit -m "feat: modelos de dados (usuário, funcionário, folha, auditoria) e fábrica da aplicação Flask"

git add app/services/auditoria.py app/services/auth.py app/routes/auth.py app/templates/login.html app/templates/menu.html
git commit -m "feat: autenticação com hash scrypt, login, logout e bloqueio após 5 tentativas"

git add app/routes/funcionarios.py app/templates/funcionarios.html app/templates/funcionario_form.html
git commit -m "feat: cadastro e busca de funcionários com validação de CPF e CPF mascarado"

git add app/services/folha.py
git commit -m "feat: serviço da folha com cálculo do líquido, bloqueio de mês fechado e auditoria"

git add tests/conftest.py tests/test_utils.py tests/test_folha_service.py
git commit -m "test: testes unitários do cálculo da folha, fechamento do mês, CPF e formatação de valores"

git add app/routes/folha.py app/templates/lancar.html app/templates/resumo.html app/templates/fechar.html
git commit -m "feat: telas de lançamento da folha, resumo mensal e confirmação de fechamento"

git add tests/test_integracao.py
git commit -m "test: testes de integração de login, permissões por perfil, fluxo da folha e entradas maliciosas"

git add README.md
git commit -m "docs: README com instruções de execução, testes, requisitos e segurança"

git push origin main
git log --oneline --date=short --format="%h %ad %s"   # SHA, data e mensagem para o formulário
```
