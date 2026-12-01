# Laya classifier + LangGraph agents sample (`laya/`)

> Part of [Decision Models Evaluation](../README.md). Run all commands from this `laya/` folder.

This sample shows how to use the **`laya-classifier`** decision model together with LLM agents built on **LangGraph / LangChain**. Laya makes the *decisions* (routing, guardrails, relevance, quality grading) with calibrated probabilities and zero output tokens. The LLM writes the text and calls tools.

📖 **Full guide:** [docs/laya-classifier.md](docs/laya-classifier.md)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

Environment variables (read from the process env, then `.env`, then Windows user env vars):

| Var | Purpose |
|---|---|
| `LITE_API`, `LITE_KEY` | Laya classifier endpoint/key (model `laya-classifier`) |
| `LITELLM_API`, `LITELLM_KEY` | LLM gateway for chat and embeddings |
| `LLM_MODEL` (optional) | chat model alias on your gateway (default `claude-haiku`) |
| `EMBEDDING_MODEL` (optional) | default `text-embedding-3-small` |

See [.env.example](.env.example).

## Examples

| Script | Shows |
|---|---|
| [01_laya_basics.py](01_laya_basics.py) | All question types, state shapes (text / JSON / transcript), both API formats, confidence-based abstain, error handling. No LLM. |
| [02_support_triage_graph.py](02_support_triage_graph.py) | **LangGraph** support agent. Laya does triage + injection guard, routes to a refusal / escalation / tool-calling billing agent / RAG agent (embeddings + Laya relevance filter), then Laya grades the reply and an LLM revises it if needed. |
| [03_laya_as_tool_agent.py](03_laya_as_tool_agent.py) | LangChain agent that calls Laya **as tools** (`laya_yes_no`, `laya_choose`, `laya_rate`) to analyse reviews. |
| [04_laya_vs_llm.py](04_laya_vs_llm.py) | Accuracy / latency / token comparison of Laya vs an LLM on intent classification. |

```powershell
.\.venv\Scripts\python 01_laya_basics.py
.\.venv\Scripts\python 02_support_triage_graph.py
.\.venv\Scripts\python 02_support_triage_graph.py -m "My invoice is wrong" --model <gateway-model-alias>
.\.venv\Scripts\python 02_support_triage_graph.py --mermaid
.\.venv\Scripts\python 03_laya_as_tool_agent.py
.\.venv\Scripts\python 04_laya_vs_llm.py --model <gateway-model-alias>
```

## REST (`.http`) files

- [http/laya-classifier.http](http/laya-classifier.http) - Laya requests with explanations
- [http/llm-gateway.http](http/llm-gateway.http) - chat, tool calls and embeddings

## Layout

```
laya_demo/
  config.py          env loading, ChatOpenAI + OpenAIEmbeddings factories for the gateway
  laya_client.py     LayaClient (sync/async), noul/choice/score builders, LayaResult helpers
  knowledge_base.py  in-memory KB (embedded on first use) + fake order/refund/escalation tools
```
