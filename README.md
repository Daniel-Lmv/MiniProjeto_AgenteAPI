# Auditor de APIs

Projeto individual de reposição da disciplina de IA Agêntica. O sistema recebe uma pasta com uma API FastAPI e produz um parecer de conformidade com o Guia de Padrões de APIs da Metrópole Sistemas.

## Arquitetura

- **Supervisor:** chat no terminal, escolha de skills sob demanda, chamada dos workers como ferramentas e consolidação do parecer. A ordem das chamadas é decidida pelo modelo.
- **Agente de normas:** RAG sobre o PDF fornecido. O texto é dividido por regra; a recuperação usa número/seção ou embeddings para perguntas sem número. A seção 14 é incluída para verificar exceções.
- **Executor:** lê arquivos por um servidor MCP local, somente leitura, e escreve/executa testes HTTP. A API roda dentro do Docker em uma cópia descartável, sem acesso à rede externa durante a execução.

Os três agentes utilizam `create_agent`, que constrói grafos LangGraph. Cada um tem suas próprias ferramentas. O supervisor não lê diretamente a pasta da API nem consulta o PDF por ferramenta própria. A decisão do parecer segue a regra 1.3 e é calculada em Python, não pelo LLM.

## Instalação

Requer Python 3.11+, Docker em execução e chave da API OpenAI. A internet é necessária para instalação de dependências e chamadas à OpenAI; o container que executa a API não possui rede externa.

Preencha `OPENAI_API_KEY` no `.env`. O modelo padrão é `openai:gpt-5.4-mini`.

```bash
python -m pip install -r requirements.txt
docker info
python -m pytest tests -q
python main.py --api ./api-pedidos
```

## Exemplos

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
