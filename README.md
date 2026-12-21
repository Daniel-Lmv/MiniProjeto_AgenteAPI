# Auditor de APIs

Projeto individual de reposição da disciplina de IA Agêntica. O sistema recebe uma pasta com uma API FastAPI e produz um parecer de conformidade com o Guia de Padrões de APIs da Metrópole Sistemas.

## Arquitetura

- **Supervisor:** chat no terminal, escolha de skills sob demanda, chamada dos workers como ferramentas e consolidação do parecer. A ordem das chamadas é decidida pelo modelo.
- **Agente de normas:** RAG sobre o PDF fornecido. O texto é dividido por regra; a recuperação usa número/seção ou embeddings para perguntas sem número. A seção 14 é incluída para verificar exceções.
- **Executor:** lê arquivos por um servidor MCP local, somente leitura, e escreve/executa testes HTTP. A API roda dentro do Docker em uma cópia descartável, sem acesso à rede externa durante a execução.

Os três agentes utilizam `create_agent`, que constrói grafos LangGraph. Cada um tem suas próprias ferramentas. O supervisor não lê diretamente a pasta da API nem consulta o PDF por ferramenta própria. A decisão do parecer segue a regra 1.3 e é calculada em Python, não pelo LLM.

## Instalação

Requer Python 3.11+, Docker em execução (Docker Desktop no Windows) e chave da API OpenAI. A internet é necessária para instalação de dependências e chamadas à OpenAI; o container que executa a API não possui rede externa.

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

Linux:

```bash
source .venv/bin/activate
cp .env.example .env
```

Preencha `OPENAI_API_KEY` no `.env`. Não publique esse arquivo. O modelo padrão é `openai:gpt-5.4-mini`.

```bash
python -m pip install -r requirements.txt
docker info
python -m pytest tests -q
python main.py --api ./api-pedidos
```

A API de exemplo e o guia fornecidos pelo professor estão incluídos, sem alteração. Para auditar outra API, troque o argumento `--api` ou use `/api CAMINHO` no chat.

## Exemplos para demonstração

1. `O que a regra 7.1 exige e quais são as exceções?` (RAG e skill de consulta, sem Docker.)
2. `Audite apenas a seção 3 do guia.` (Auditoria parcial, MCP, HTTP e parecer.)
3. `Explique a regra 3.2 do último parecer.` (Skill de explicação.)
4. `Audite toda a API.` (Auditoria das 56 regras; pode exigir muitas chamadas de modelo.)

Também é possível executar uma pergunta isolada:

```bash
python main.py --api ./api-pedidos --pergunta "O que a regra 14.3 exige?"
```

## Saída

Cada auditoria recebe uma pasta em `saidas/`, contendo `parecer.json`, `parecer.md`, `historico.json` e `testes/`. O rascunho é salvo durante a execução. Se faltarem regras ou referências válidas, a aplicação não emite parecer final. Em auditoria parcial a decisão vale apenas para as regras selecionadas.

## Arquivos para estudar

- `main.py`: entrada do chat e configuração do modelo.
- `src/agentes.py`: três agentes, ferramentas dos workers, skills e registro de resultados.
- `src/normas.py`: leitura do PDF, divisão por regra e recuperação RAG.
- `src/mcp_files.py`, `src/mcp_client.py`: servidor e cliente MCP por stdio.
- `src/executor.py`: Docker, execução dos testes e registro de evidências.
- `src/parecer.py`: decisão determinística, JSON e Markdown.
- `skills/`: quatro procedimentos em Markdown.
- `tests/test_parecer.py`: testes locais da regra de decisão e recuperação exata.

## Limitações desta versão inicial

Os testes unitários e a sintaxe foram verificados, mas a integração com OpenAI, MCP e Docker ainda precisa ser executada no ambiente do aluno. Os testes HTTP são gerados pelo modelo e devem ser revisados; uma referência existente não garante que a evidência sustente o status atribuído. A auditoria completa deve ser conferida antes da entrega. O isolamento é local, via Docker, sem rede no runtime, e não equivale a uma sandbox de segurança absoluta para código malicioso. A instalação depende das dependências originais da API e pode falhar; não altere a API auditada para fazê-la passar. Não audite repositórios que contenham segredos reais sem revisar o que será enviado ao provedor do modelo; a redação básica de segredos não é uma garantia de proteção.
