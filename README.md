# Sistema Integrado de Saúde e Bem-Estar — Back-end

API REST em **Monólito Modular** (arquitetura **Cliente-Servidor**) desenvolvida para a Atividade Avaliativa Final da disciplina **Engenharia de Software II** (UFPI – Campus Senador Helvídio Nunes de Barros – Picos).

- **Docente:** Prof. Raí Araújo de Miranda
- **Discentes:** Antônio Jonathan Santos Sátiro, Cauã Aquino Honorato Oliveira e Luan Cristian da Silva Rufino

---

## 1. Visão Geral e Arquitetura

O sistema unifica em um único ecossistema back-end as informações de **treino**, **diário alimentar**, **alertas diários** e **agendamento com profissionais de saúde** (nutricionistas e educadores físicos), reduzindo a fragmentação que leva ao abandono da rotina saudável.

Seguindo os artefatos planejados nas etapas anteriores da disciplina, o servidor foi estruturado como um **Monólito Modular** dividido internamente em três módulos de negócio com separação em camadas (`controlador → servico → repositorio → modelos`, equivalente a `Controller → Service → Repository → Model/Entity`):

```text
projeto-backend/
├── aplicacao/
│   ├── __init__.py
│   ├── principal.py                     # Fábrica FastAPI, tratamento de erros e rotas
│   ├── nucleo/
│   │   ├── __init__.py
│   │   ├── configuracao.py              # Configurações (BD, chave JWT, expiração)
│   │   ├── banco_dados.py               # Conexão SQLite e criação do esquema relacional
│   │   ├── excecoes.py                  # Exceções de domínio (400, 401, 403, 404, 409)
│   │   └── seguranca.py                 # Hash PBKDF2-HMAC-SHA256, JWT HS256 e perfis
│   └── modulos/
│       ├── __init__.py
│       ├── autenticacao/                # Módulo Core: Autenticação e Perfis (RF01, RNF02)
│       ├── rotina/                      # Módulo Automação e Rotina (RF02, RF03, RF05)
│       └── profissional/                # Módulo Integração Profissional (RF04)
├── testes/
│   ├── __init__.py
│   ├── conftest.py                      # Banco SQLite temporário isolado por teste
│   ├── teste_unitario_dominio.py        # Testes unitários (Caixa-Branca)
│   ├── teste_integracao_api.py          # Testes de integração/sistema (CT01–CT10)
│   └── cenarios/
│       └── saude_bem_estar.feature      # Cenários BDD em Gherkin (português)
├── documentacao/
│   ├── DOCUMENTACAO_ENTREGA.md          # Documento resumido da entrega (13 tópicos)
│   └── documentacao_entrega.tex         # Versão LaTeX pronta para compilar no Overleaf
├── pytest.ini
├── requirements.txt
└── .gitignore
```

---

## 2. Tecnologias Utilizadas

- **Linguagem:** Python 3.10+ (validado em Python 3.14.8)
- **Framework Web:** FastAPI + Uvicorn (OpenAPI/Swagger automático)
- **Validação de Dados:** Pydantic v2
- **Banco de Dados:** SQLite 3 (`sqlite3` nativo com `PRAGMA foreign_keys = ON`)
- **Segurança:** PBKDF2-HMAC-SHA256 com salt aleatório + JWT HS256
- **Testes:** `pytest`, `httpx` (`TestClient`) e `pytest-cov`

---

## 3. Como Executar Localmente

### Pré-requisitos
- Python 3.10 ou superior instalado.

### Passo a passo (Windows PowerShell)

```powershell
# 1. Acesse a pasta do projeto
cd "projeto-backend"

# 2. Crie (se ainda não existir) e ative o ambiente virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Inicie o servidor da API (escolha uma das duas formas abaixo)
uvicorn aplicacao.principal:aplicacao --reload
# ou executando diretamente:
python aplicacao/principal.py
```

> **Linux/macOS:** substitua `.\.venv\Scripts\Activate.ps1` por `source .venv/bin/activate`.

Após iniciar o servidor:
- **Documentação interativa (Swagger UI):** `http://127.0.0.1:8000/docs`
- **Redoc:** `http://127.0.0.1:8000/redoc`
- **Verificação de status:** `GET http://127.0.0.1:8000/status`

### Como usar pela interface Swagger (`/docs`)
1. Abra `http://127.0.0.1:8000/docs` no navegador.
2. Cadastre um usuário em `POST /autenticacao/usuarios`.
3. Faça login em `POST /autenticacao/login`, copie o campo `token_acesso`, clique no botão **Authorize** no topo direito do Swagger e cole o token.
4. Registre treinos em `POST /treinos` (e marque como concluído em `PATCH /treinos/{treino_id}/concluir`) e refeições em `POST /refeicoes`.
5. Consulte `GET /painel` e `GET /alertas` para visualizar o resumo calórico unificado e os alertas automáticos do dia.
6. Para testar a integração profissional, cadastre um profissional em `POST /autenticacao/profissionais`, solicite um agendamento com o token do usuário em `POST /agendamentos` e, depois de logar como profissional, consulte `GET /notificacoes` e confirme em `PATCH /agendamentos/{agendamento_id}/confirmar`.

---

## 4. Como Executar os Testes Automatizados

Com o ambiente virtual ativo dentro de `projeto-backend/`:

```powershell
pytest -v --cov=aplicacao --cov-report=term-missing
```

- **Testes unitários e de integração:** `testes/teste_unitario_dominio.py` e `testes/teste_integracao_api.py` (15 casos de teste automatizados, 100% aprovados e 92% de cobertura total).
- **Especificação BDD:** cenários em Gherkin disponíveis em `testes/cenarios/saude_bem_estar.feature`.

---

## 5. Principais Endpoints da API

| Módulo | Método e Rota | Descrição | Requisito |
|---|---|---|---|
| **Sistema** | `GET /status` | Verifica disponibilidade da API | — |
| **Autenticação** | `POST /autenticacao/usuarios` | Cadastra usuário final (aluno) | RF01, RNF02 |
| **Autenticação** | `POST /autenticacao/profissionais` | Cadastra nutricionista / educador físico | RF01, RNF02 |
| **Autenticação** | `POST /autenticacao/login` | Autentica e retorna JWT Bearer (`token_acesso`) | RF01, RNF02 |
| **Autenticação** | `GET /autenticacao/eu` / `PUT /autenticacao/eu` | Consulta e atualiza perfil autenticado | RF01 |
| **Autenticação** | `GET /autenticacao/profissionais` | Lista profissionais disponíveis | RF01, RF04 |
| **Rotina** | `POST /treinos`, `GET /treinos`, `PUT /treinos/{id}`, `PATCH /treinos/{id}/concluir`, `DELETE /treinos/{id}` | Gestão completa de treinos | RF02 |
| **Rotina** | `POST /refeicoes`, `GET /refeicoes`, `PUT /refeicoes/{id}`, `DELETE /refeicoes/{id}` | Diário alimentar e macronutrientes | RF02 |
| **Rotina** | `GET /painel?data=AAAA-MM-DD` | Painel único com cruzamento calórico | RF03 |
| **Rotina** | `GET /alertas?data=AAAA-MM-DD` | Alertas organizacionais automáticos | RF05 |
| **Profissional** | `POST /agendamentos` | Solicita agendamento verificando disponibilidade | RF04 |
| **Profissional** | `GET /agendamentos`, `GET /agendamentos/{id}` | Consulta agendamentos do usuário/profissional | RF04 |
| **Profissional** | `PATCH /agendamentos/{id}/confirmar`, `PATCH /agendamentos/{id}/cancelar` | Confirmação pelo profissional ou cancelamento | RF04 |
| **Profissional** | `GET /notificacoes` | Lista notificações de solicitações do profissional | RF04 |
