<div align="center">

# 🫀 Pulseboard-AI

**Agente de IA que organiza o seu dia num quadro do Trello — a partir de uma conversa.**
Google ADK · Gemini · py-trello · JSON Hub · TCP/IP Inspector

[![CI](https://github.com/MatheusSSiqueira/Pulseboard-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/MatheusSSiqueira/Pulseboard-AI/actions/workflows/ci.yml)
[![CodeQL](https://github.com/MatheusSSiqueira/Pulseboard-AI/actions/workflows/codeql.yml/badge.svg)](https://github.com/MatheusSSiqueira/Pulseboard-AI/actions/workflows/codeql.yml)
[![Live Demo](https://img.shields.io/badge/demo-Vercel-000000?logo=vercel)](https://pulseboard-ai-web.vercel.app/)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

🌐 **[Acessar página interativa (Vercel)](https://pulseboard-ai-web.vercel.app/)**

</div>

Projeto do **Desafio DIO** (base: [`agents/agent04`](https://github.com/digitalinnovationone/agent-carbon-footprint/tree/main/agents/agent04)),
evoluído com validação **JSON Hub** e diagnóstico de rede **DaemonCore-style TCP/IP Inspector** embutidos no *pipeline* de ferramentas.

## 📸 Demonstração (`adk web` + Trello real)

![Conversa no adk web (Pulseboard AI) ao lado do quadro DIO no Trello](assets/demo.png)

## ✨ O que o agente faz

1. Abre a conversa com a data de hoje e pergunta as tarefas do dia.
2. Cria um card por tarefa (nome, descrição e data) na lista **A fazer**.
3. Lista tarefas (todas ou por status) e move cards entre **A fazer → Em andamento → Concluído**.
4. Remove (arquiva) tarefas, trabalha com **vários quadros** e importa/exporta tarefas em JSON.

### 🧰 Ferramentas

| Grupo | Ferramenta | Função |
|---|---|---|
| Trello | `get_temporal_context` | Data/hora atual |
| | `adicionar_tarefa` | Cria card em *A fazer* (nome, descrição, data, quadro) |
| | `listar_tarefas` | Todas ou por status |
| | `mudar_status_tarefa` | Move entre listas (aceita “conduído”, “done”, “CONCLUIDO”…) |
| | `remover_tarefa` | Arquiva o card |
| | `listar_quadros` | Quadros disponíveis |
| JSON Hub | `json_hub_validar` / `_formatar` / `_consultar` / `_comparar` | Valida, formata/minifica, consulta por caminho, *diff* |
| | `importar_tarefas_json` / `exportar_tarefas_json` | Tarefas em lote, validadas por JSON Schema |
| TCP/IP Inspector | `inspetor_interfaces` | Interfaces, IPs, estado |
| | `inspetor_conexoes` | Portas em escuta / conexões TCP |
| | `inspetor_conectividade` | DNS + TCP + TLS com latência em ms |
| | `inspetor_varredura_portas` | Varredura limitada, só alvos próprios |

## 🚀 Melhoria escolhida: JSON Hub + TCP/IP Inspector **no pipeline**

Não são só ferramentas extras: eles interceptam *toda* chamada de ferramenta via `before_tool_callback` / `after_tool_callback` do ADK ([`pulseboard/pipeline.py`](pulseboard/pipeline.py)).

```mermaid
flowchart LR
  U[Usuário no adk web] --> G[Gemini]
  G -->|tool call| B{{before_tool}}
  B -->|1 JSON Hub: valida args por JSON Schema| B
  B -->|2 Inspector: DNS/TCP/TLS api.trello.com| B
  B -->|ok| T[Ferramenta Trello / Hub / Inspector]
  B -.->|erro estruturado| G
  T --> A{{after_tool}}
  A -->|3 JSON Hub: envelope ok| A
  A -->|4 auditoria: latência + resultado| S[(session state)]
  A --> G
```

* **JSON Hub**: argumentos inválidos (nome vazio, data `amanhã`...) voltam ao modelo como erro estruturado, que se autocorrige; respostas têm envelope `{"ok": ...}` garantido.
* **TCP/IP Inspector**: antes de qualquer chamada ao Trello, uma checagem (cache de 30 s) evita falhas obscuras e devolve um diagnóstico (`dns`/`tcp`/`tls`).
* **Segurança**: a varredura exige `autorizado=true`, limita a 100 portas / 16 hosts e só aceita loopback, redes privadas ou `NET_INSPECTOR_ALLOWLIST`.

### Como testei
`pytest` (21 testes, quadro Trello simulado, sockets reais em `127.0.0.1`) roda no CI em Python 3.10–3.13, e `python -m pulseboard.cli doctor` valida credenciais, rede e quadro reais. No `adk web`, experimente: *“importe estas tarefas: [{\"nome\":\"Estudar ADK\"}]”*, *“mova Estudar ADK para conduído”*, *“por que o Trello não responde?”*.

## ⚙️ Configuração

### 1. Trello
1. Crie um quadro **DIO** com as listas **A fazer**, **Em andamento** e **Concluído** (ou rode `python -m pulseboard.cli setup-board`).
2. Em <https://trello.com/power-ups/admin> crie um Power-Up e gere **API Key**, **Secret** e **Token**.

### 2. Ambiente (Python ≥ 3.10)
```bash
git clone https://github.com/MatheusSSiqueira/Pulseboard-AI && cd Pulseboard-AI
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.exemplo .env      # preencha GOOGLE_API_KEY (AI Studio) e as chaves do Trello
python -m pulseboard.cli doctor
```

### 3. Rodar
```bash
python -m pulseboard   # abre o adk web com a marca "Pulseboard AI" (use também: make run)
```
Depois de rodar o comando acima, acesse `http://localhost:8000` na sua máquina (ou abra a porta `8000` na aba **Portas** do GitHub Codespaces) e selecione o agente `pulseboard`. O `adk web` puro continua funcionando, mas exibe o título padrão "Agent Development Kit" (o ADK só permite trocar a marca por flags).

- **GitHub Codespaces:** `python -m pulseboard` já adiciona `--allow_origins '*'` automaticamente (sem isso o proxy do Codespaces causa `403` nos arquivos da UI e tela preta).
- **Modelo:** o padrão é `gemini-3.5-flash-lite`; se o Google descontinuar o modelo para a sua conta (erro `404 NOT_FOUND`), ajuste `PULSEBOARD_MODEL` no `.env`.
- **Atalhos e Docker:** `make setup | doctor | run | test | lint` ou `docker compose up`.

> A chave gratuita do Gemini tem limite diário; para testar sem gastar cota, use `pytest` e o `doctor`.

## 🗂️ Estrutura
```
pulseboard/         agent.py · pipeline.py · json_hub.py · net_inspector.py · trello_service.py · cli.py · tools/
tests/              pytest (Trello simulado)
web/                página de apresentação interativa (pronta para deploy na Vercel)
assets/             logo e print de demonstração (`demo.png`)
.github/            CI, CodeQL, Dependabot, templates, CODEOWNERS
```

## 🔀 Fluxo de contribuição (GitHub Flow)
`main` (estável) · `develop` (integração de contribuições) → crie `feat/…` ou `fix/…` a partir de `develop` → PR mirando em `develop` → CI + CodeQL verdes → *squash merge*. Veja [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) e [CHANGELOG.md](CHANGELOG.md).

## 🔐 Segurança
`.env` está no `.gitignore`; nenhuma chave é versionada. Se vazar um token, revogue-o em <https://trello.com/power-ups/admin>.

Licença [MIT](LICENSE).
