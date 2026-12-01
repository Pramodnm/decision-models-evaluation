# Decision Models Evaluation

Hands-on samples for **evaluating "System One" decision models** — small, fast classifiers that answer structured questions with calibrated probabilities — and for combining them with **LLM agents** (the "System Two" that writes text and calls tools).

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 🎯 Objective

LLMs are often used for decisions that don't need generated text: routing a request, checking for prompt injection, judging whether a document is relevant, or grading an answer. Decision models make these calls with **zero output tokens** and **calibrated confidence** per label. This repo helps you answer three questions for each decision model:

1. **What can it do?** Which question types it supports, which input shapes it accepts, and where it fails.
2. **How do I use it in an agent?** As a router, guardrail, relevance filter, quality gate, or a tool the LLM can call.
3. **Is it worth it?** Accuracy, latency and token cost compared with asking an LLM the same question.

Each decision model lives in its own folder with its own dependencies, docs and runnable samples:

| Folder | Decision model | Agent stack | Status |
|---|---|---|---|
| [`jev/`](jev/README.md) | **TypeSafe Jev** (`typesafe/jev-router`) | FastAPI + OpenAI SDK, Gemini specialist swarm, 10-chapter course | ✅ |
| [`laya/`](laya/README.md) | **Laya classifier** (`laya-classifier`) | LangGraph / LangChain agents, embeddings RAG, `.http` files | ✅ |
| [`microsoft/`](microsoft/README.md) | Microsoft decision models | _planned_ | 🚧 |

## 🏛️ Repository layout

```mermaid
flowchart LR
    root[decision-models-evaluation]
    root --> jev["jev/<br/>TypeSafe Jev router<br/>FastAPI · course · examples"]
    root --> laya["laya/<br/>Laya classifier<br/>LangGraph · docs · .http"]
    root --> ms["microsoft/<br/>(planned experiments)"]
    root --> docs["docs/<br/>verification · adding a model"]
    root --> scripts["scripts/<br/>scan_secrets.py"]
```

## 🧠 The pattern every module demonstrates

```mermaid
flowchart TD
    U([User message]) --> D1{{"Decision model<br/>intent · injection · complexity"}}
    D1 -- "low confidence / unsafe" --> H[Refuse or escalate to a human]
    D1 -- "confident route" --> A["LLM specialist agent<br/>(tools, RAG, reasoning)"]
    A --> R[Draft reply]
    R --> D2{{"Decision model<br/>quality gate: answers? next step?"}}
    D2 -- "pass" --> O([Final reply])
    D2 -- "fail" --> V[LLM revises the reply] --> O
```

```mermaid
sequenceDiagram
    participant App as Agent graph
    participant DM as Decision model (System One)
    participant LLM as LLM (System Two)
    App->>DM: state + questions (noul / choice / score)
    DM-->>App: probabilities per label (0 output tokens)
    alt confidence >= threshold
        App->>LLM: route to specialist with tools
        LLM-->>App: draft answer
        App->>DM: grade the draft
        DM-->>App: quality probabilities
    else uncertain
        App-->>App: ask user / escalate
    end
```

### Jev vs Laya at a glance

| | Jev | Laya |
|---|---|---|
| Question types | `noul` (yes/no), `choice`, `score` | `noul`, `choice`, `score`, `box`; OpenAI-style `predicate` / `choice` / `score` |
| API | OpenAI-compatible router | LiteLLM `POST /v1/systemone` and `POST /v1/decisions` |
| Sample focus | Confidence gating, speculative fan-out, multi-agent pipeline, FastAPI service | Triage + injection guard, tool-calling and RAG agents, quality gate, Laya-as-a-tool, Laya vs LLM benchmark |
| Docs | [jev/README.md](jev/README.md), [jev/course/](jev/course/00_course_overview.md) | [laya/README.md](laya/README.md), [laya/docs/laya-classifier.md](laya/docs/laya-classifier.md) |

## ✅ Prerequisites

- **Python 3.10+** (tested with 3.14 on Windows)
- An **OpenAI-compatible gateway** (for example a [LiteLLM proxy](https://docs.litellm.ai/docs/simple_proxy) or OmniRoute) that exposes:
  - the decision model you want to evaluate (Jev and/or `laya-classifier`)
  - a chat model with tool calling (Claude, GPT, Gemini, ...)
  - an embedding model (for example `text-embedding-3-small`) — Laya RAG sample only
- API keys for that gateway, set as **environment variables** or in a git-ignored `.env` file
- Optional: VS Code with the [REST Client](https://marketplace.visualstudio.com/items?itemName=humao.rest-client) extension for the `.http` files

| Module | Environment variables |
|---|---|
| `jev/` | `OMNIROUTER_BASE_URL`, `OMNIROUTER_API_KEY`, `JEV_MODEL`, `SPECIALIST_MODEL` — see [jev/.env.example](jev/.env.example) |
| `laya/` | `LITE_API`, `LITE_KEY` (Laya), `LITELLM_API`, `LITELLM_KEY` (LLM gateway), `LLM_MODEL`, `EMBEDDING_MODEL` — see [laya/.env.example](laya/.env.example) |

> Model names differ per gateway. Put **your** aliases in the module's `.env` (`LLM_MODEL=...`, `SPECIALIST_MODEL=...`). The committed defaults are generic names.

## 🚀 Getting started

```powershell
git clone https://github.com/Pramodnm/decision-models-evaluation.git
cd decision-models-evaluation
```

Each module has its own virtual environment.

**Laya + LangGraph**

```powershell
cd laya
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env        # then fill in the values
.\.venv\Scripts\python 01_laya_basics.py            # no LLM needed
.\.venv\Scripts\python 02_support_triage_graph.py   # full LangGraph agent
.\.venv\Scripts\python 04_laya_vs_llm.py            # benchmark vs an LLM
```

**Jev + Gemini specialists**

```powershell
cd jev
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env        # then fill in the values
.\.venv\Scripts\python examples\01_jev_primitives.py
.\.venv\Scripts\python app\main.py                  # interactive CLI demo
.\.venv\Scripts\python app\api.py                   # FastAPI, Swagger UI at http://localhost:8000/docs
```

On macOS/Linux use `source .venv/bin/activate`, `cp` and forward slashes.

## 🔐 Verification and publishing safety

- [docs/verification.md](docs/verification.md) — how each module was verified, the secret/PII scan, and a pre-publish checklist.
- `python scripts/scan_secrets.py` — scans tracked files for key patterns and for the actual values of your secret env vars.

## ➕ Adding another decision model

See [docs/adding-a-decision-model.md](docs/adding-a-decision-model.md). The `microsoft/` folder is reserved for upcoming Microsoft decision-model experiments.

## 📚 References

- Original Jev course repository: [Pramodnm/Jev_Learning](https://github.com/Pramodnm/Jev_Learning) — this repo is its continuation (renamed), with the Jev content now under [`jev/`](jev/README.md)
- [Laya classifier guide](laya/docs/laya-classifier.md) — capabilities, question types, limitations and lessons learned
- [Jev 10-chapter course](jev/course/00_course_overview.md)
- [LangGraph](https://langchain-ai.github.io/langgraph/) · [LangChain](https://python.langchain.com/) · [LiteLLM proxy](https://docs.litellm.ai/)

## 📄 License

[MIT](LICENSE)
