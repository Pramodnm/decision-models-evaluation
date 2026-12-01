"""03 - Laya exposed as tools for a LangChain tool-calling agent.

Here the *LLM* decides when to call Laya. Useful for batch/analysis work where
the agent needs reliable, calibrated labels for many items instead of
"eyeballing" them in its own reasoning.

    python 03_laya_as_tool_agent.py
    python 03_laya_as_tool_agent.py --model <gateway-model-alias>
"""

from __future__ import annotations

import argparse
import json

from langchain.agents import create_agent
from langchain_core.tools import tool

from laya_demo import LayaClient, choice, noul, score
from laya_demo.config import get_chat_model, llm_model

laya = LayaClient()

REVIEWS = {
    "R1": "Absolutely love it. Setup took 5 minutes and support answered within the hour.",
    "R2": "The app crashes every time I open a large file. I've lost work twice. Fix this or I'm leaving.",
    "R3": "It's fine I guess. Does what it says, nothing special.",
    "R4": "Billed me for a year when I chose monthly. Want my money back.",
    "R5": "Great features but the new pricing is too expensive for small teams.",
}


@tool
def list_reviews() -> dict:
    """Return all product reviews keyed by review id."""
    return REVIEWS


@tool
def laya_yes_no(texts: dict[str, str], question: str) -> dict:
    """Ask a yes/no question about each text. Returns P(yes) between 0 and 1 per text id.
    Use for checks such as 'Does the reviewer report a bug?'."""
    return {k: round(laya.classify(v, {"q": noul(question)}).prob("q"), 3) for k, v in texts.items()}


@tool
def laya_choose(texts: dict[str, str], question: str, options: dict[str, str]) -> dict:
    """Pick exactly one option per text. `options` maps label -> short description.
    Returns {id: {"label": ..., "confidence": ...}}."""
    out = {}
    for k, v in texts.items():
        r = laya.classify(v, {"q": choice(question, options)})
        out[k] = {"label": r.choice("q"), "confidence": round(r.confidence("q"), 3)}
    return out


@tool
def laya_rate(texts: dict[str, str], question: str, levels: list[str]) -> dict:
    """Rate each text on an ordered scale (levels from lowest to highest).
    Returns {id: {"level": ..., "score": expected index}}."""
    out = {}
    for k, v in texts.items():
        r = laya.classify(v, {"q": score(question, levels)})
        out[k] = {"level": r.level("q"), "score": round(r.score("q"), 2)}
    return out


SYSTEM_PROMPT = """You are a product-feedback analyst.
Never guess labels yourself: use the laya_* tools to classify reviews and base your report on their output.
Report probabilities/confidences you received. Keep the final report short and use a markdown table."""

TASK = """Analyse all product reviews.
1. Sentiment of each review (negative / neutral / positive).
2. Which reviews report a software bug, and which ask for a refund?
3. Produce a prioritised follow-up list for the support team with a one-line reason each."""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=None, help=f"LLM model (default: {llm_model()})")
    args = parser.parse_args()

    agent = create_agent(
        get_chat_model(args.model),
        tools=[list_reviews, laya_yes_no, laya_choose, laya_rate],
        system_prompt=SYSTEM_PROMPT,
    )
    result = agent.invoke({"messages": [{"role": "user", "content": TASK}]})

    print("Tool calls made by the agent:")
    for msg in result["messages"]:
        for call in getattr(msg, "tool_calls", None) or []:
            args_preview = {k: v for k, v in call["args"].items() if k != "texts"}
            print(f"  -> {call['name']}({json.dumps(args_preview)[:150]})")
    print("\n" + result["messages"][-1].content)


if __name__ == "__main__":
    main()
