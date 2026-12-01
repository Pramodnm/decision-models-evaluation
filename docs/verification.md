# Verification

How this repository was verified before publishing, and how to repeat the checks.

## 1. Secret and PII scan

Run before every push:

```powershell
python scripts/scan_secrets.py --deny <internal-hostname> --deny <your-work-email>
```

The script scans every tracked or untracked (non-ignored) file for:

| Check | Examples |
|---|---|
| Credential patterns | `sk-...` keys, GitHub tokens, AWS keys, private keys, literal `Bearer` tokens, JWTs, hard-coded `api_key = "..."` |
| Actual secret values | The current values of `LITE_KEY`, `LITELLM_KEY`, `OMNIROUTER_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY` (if set), so a pasted key is caught even without a known prefix |
| Deny-list terms | Anything you pass with `--deny`: internal hostnames, company names, personal emails, private model aliases |

The scan only reads env var values from the current process. On Windows, if your keys are user-level variables that your shell doesn't see, load them first:

```powershell
foreach ($n in 'LITE_KEY','LITELLM_KEY','OMNIROUTER_API_KEY') { $v=[Environment]::GetEnvironmentVariable($n,'User'); if ($v) { Set-Item "env:$n" $v } }
```

### Sanitization applied for the public release

- No API keys are stored anywhere in the repo. All code reads them from env vars or a git-ignored `.env` file.
- Internal gateway hostnames were replaced with placeholders (`https://<your-litellm-proxy-host>`).
- Deployment-specific model aliases were replaced with generic names (`claude-haiku`, `text-embedding-3-small`, `gemini-3.7-flash`, `typesafe/jev-1.13.0`). Put your own aliases in the module's `.env`.
- `.http` files use `{{$processEnv ...}}` for keys and variables for model names.
- Commits use a GitHub `noreply` email.

Result at publish time: **47 files scanned, 2 secret values checked, 7 deny-list terms, 0 findings.**

## 2. Laya module (`laya/`)

Run from `laya/` with `LITE_API`, `LITE_KEY`, `LITELLM_API`, `LITELLM_KEY` set:

| Script | Expected result |
|---|---|
| `01_laya_basics.py` | Every section prints probabilities; the error-handling section catches a `LayaError` |
| `02_support_triage_graph.py` | the demo messages route to `billing_agent` (tool calls), `knowledge_agent` (RAG over embeddings), `escalate` and `refuse` (prompt injection); the quality gate passes or triggers one revision |
| `03_laya_as_tool_agent.py` | The agent calls `laya_yes_no` / `laya_choose` / `laya_rate` and summarizes the reviews |
| `04_laya_vs_llm.py` | Both models 12/12; Laya uses ~14x fewer tokens. Latency depends on the deployment, so compare it yourself |

`02_support_triage_graph.py --mermaid` prints the graph without calling any API.

The REST calls in [`laya/http/`](../laya/http) can be sent with the VS Code REST Client to check the endpoints directly.

## 3. Jev module (`jev/`)

Run from `jev/`:

```powershell
python -m compileall -q .                     # syntax check, no network needed
python examples/01_jev_primitives.py          # needs OMNIROUTER_BASE_URL / OMNIROUTER_API_KEY
python app/api.py                             # then GET http://localhost:8000/v1/health
```

At reorganization time the Jev module was compile-checked only. Its code was not changed apart from config defaults and the CLI banner, which now shows the configured gateway URL.

## 4. Pre-publish checklist

- [ ] `python scripts/scan_secrets.py --deny ...` returns `No secrets found.`
- [ ] `git status --ignored` shows `.env` and `.venv/` as ignored, not staged
- [ ] `git log --format='%an <%ae>'` shows only public/noreply identities
- [ ] Each module's samples run with the documented env vars
- [ ] Links in the READMEs resolve (the `jev/` and `laya/` docs use relative links)
