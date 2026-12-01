# Adding a decision model

Use this guide to add a new model (for example a Microsoft decision model) next to `jev/` and `laya/`.

## Folder layout

```
<model>/
  README.md            what the model is, setup, how to run the samples
  .env.example         every env var the samples read (placeholders only)
  requirements.txt     own dependencies - each module has its own venv
  docs/<model>.md      capabilities, API shape, limitations, lessons learned
  http/*.http          raw REST calls using {{$processEnv ...}} for secrets
  01_basics.py         every question/answer type, no LLM involved
  02_agent_*.py        the model inside an agent (router / guardrail / quality gate)
  03_vs_llm.py         same task done by the model and by an LLM: accuracy, latency, tokens
```

## What to cover

1. **Capabilities**: question types, input shapes, batch limits, and what confidence or probability output it returns.
2. **Agent patterns**: at least one of: routing, guardrail, relevance filter, quality gate, or the model exposed as an LLM tool.
3. **Evaluation**: a small labelled dataset and a side-by-side comparison with an LLM, like `laya/04_laya_vs_llm.py`.
4. **Limitations**: where it gets things wrong, and question wording that helped.

## Rules

- Read endpoints, keys and model ids **only** from env vars or a git-ignored `.env` file.
- Use generic model names in committed files; put deployment-specific aliases in `.env`.
- Add a row to the module table and the "at a glance" comparison in the [root README](../README.md).
- Run `python scripts/scan_secrets.py` before committing.
