"""04 - Laya vs. an LLM for the same classification task.

Runs a small labelled intent dataset through:
  * Laya (``/v1/systemone``, ``choice`` question)
  * an LLM with structured output (LLM_MODEL)

and prints accuracy, latency and token usage so you can see the trade-off.

    python 04_laya_vs_llm.py
    python 04_laya_vs_llm.py --model <gateway-model-alias>
"""

from __future__ import annotations

import argparse
import asyncio
import statistics
import time
from typing import Literal

from pydantic import BaseModel

from laya_demo import LayaClient, choice
from laya_demo.config import get_chat_model, llm_model

INTENTS = {
    "billing": "charges, refunds, invoices, payments, pricing",
    "technical": "errors, bugs, outages, login problems, API usage",
    "account": "profile, users, passwords, permissions, data export",
    "other": "anything else, e.g. feedback, sales, general questions",
}

DATASET = [
    ("I was charged twice this month, please fix it.", "billing"),
    ("Can I get a copy of last month's invoice?", "billing"),
    ("Your annual plan is too pricey, any discounts for NGOs?", "billing"),
    ("The dashboard shows a blank page after the latest release.", "technical"),
    ("API returns 429 even though we send few requests.", "technical"),
    ("Mobile app crashes when uploading photos.", "technical"),
    ("How do I add a new user to my workspace?", "account"),
    ("I forgot my password and the reset email never arrives.", "account"),
    ("Please delete my account and all my data.", "account"),
    ("Just wanted to say your team is awesome!", "other"),
    ("Do you have an office in Berlin? We'd like to visit.", "other"),
    ("Is there a roadmap for the dark mode feature?", "other"),
]


class Intent(BaseModel):
    intent: Literal["billing", "technical", "account", "other"]


async def run_laya(laya: LayaClient) -> list[tuple[str, float, int]]:
    async def one(text: str):
        r = await laya.aclassify(text, {"intent": choice("What is the customer's request about?", INTENTS)})
        return r.choice("intent"), r.latency_ms, r.usage.get("input_tokens", 0) + r.usage.get("output_tokens", 0)

    return await asyncio.gather(*[one(t) for t, _ in DATASET])


async def run_llm(model: str | None) -> list[tuple[str, float, int]]:
    llm = get_chat_model(model, temperature=0).with_structured_output(Intent, include_raw=True)
    prompt = "Classify the customer's request into one intent.\n" + "\n".join(
        f"- {k}: {v}" for k, v in INTENTS.items()
    )

    async def one(text: str):
        t = time.perf_counter()
        out = await llm.ainvoke([("system", prompt), ("user", text)])
        usage = out["raw"].usage_metadata or {}
        label = out["parsed"].intent if out["parsed"] else "?"
        return label, (time.perf_counter() - t) * 1000, usage.get("total_tokens", 0)

    return await asyncio.gather(*[one(t) for t, _ in DATASET])


def report(name: str, results: list[tuple[str, float, int]]) -> None:
    correct = sum(pred == gold for (pred, _, _), (_, gold) in zip(results, DATASET))
    latencies = [lat for _, lat, _ in results]
    tokens = sum(tok for _, _, tok in results)
    print(
        f"{name:32s} accuracy={correct}/{len(DATASET)}  "
        f"median latency={statistics.median(latencies):6.0f} ms  total tokens={tokens}"
    )


async def main_async(model: str | None) -> None:
    laya = LayaClient()
    laya_res, llm_res = await asyncio.gather(run_laya(laya), run_llm(model))

    print(f"{'text':58s} {'gold':10s} {'laya':10s} {'llm':10s}")
    for (text, gold), (lp, _, _), (mp, _, _) in zip(DATASET, laya_res, llm_res):
        mark = lambda p: p + ("" if p == gold else " x")
        print(f"{text[:57]:58s} {gold:10s} {mark(lp):10s} {mark(mp):10s}")
    print()
    report(f"Laya ({laya.model})", laya_res)
    report(f"LLM ({model or llm_model()})", llm_res)
    print("\nNote: Laya produces 0 output tokens and returns calibrated probabilities for every label.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=None, help=f"LLM model (default: {llm_model()})")
    asyncio.run(main_async(parser.parse_args().model))


if __name__ == "__main__":
    main()
