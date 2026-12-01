"""Small, dependency-light client for the Laya decision model.

Laya is not a chat model - it is a *decision* (classification) model exposed by
LiteLLM on two endpoints:

* ``POST /v1/systemone``  - System One format: named questions (dict), ``state`` input.
                            Question types: ``noul`` | ``choice`` | ``score`` | ``box``.
* ``POST /v1/decisions``  - OpenAI Decisions format: ordered questions (list), ``input``.
                            Question types: ``predicate`` | ``choice`` | ``score`` | ``box``.

Calling ``/v1/chat/completions`` with ``model="laya-classifier"`` fails.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import httpx

from . import config

State = str | Mapping[str, Any] | Sequence[Mapping[str, Any]]


# ---- Question builders (System One format) ---------------------------------

def noul(instructions: str) -> dict:
    """Yes/no question. Answer is ``noul`` = P(yes) in [0, 1]."""
    return {"type": "noul", "instructions": instructions}


def choice(instructions: str, criteria: Mapping[str, str]) -> dict:
    """Pick one label. ``criteria`` maps label -> description (must be a dict)."""
    return {"type": "choice", "instructions": instructions, "criteria": dict(criteria)}


def score(instructions: str, levels: Sequence[str]) -> dict:
    """Ordinal rating. ``levels`` are ordered from lowest (index 0) to highest."""
    return {"type": "score", "instructions": instructions, "criteria": list(levels)}


# ---- Results -----------------------------------------------------------------

@dataclass
class LayaResult:
    answers: dict[str, dict]
    usage: dict = field(default_factory=dict)
    model: str | None = None
    latency_ms: float = 0.0
    raw: dict = field(default_factory=dict)

    def prob(self, name: str) -> float:
        """P(yes) for a ``noul`` question."""
        return float(self.answers[name]["noul"])

    def yes(self, name: str, threshold: float = 0.5) -> bool:
        return self.prob(name) >= threshold

    def choice(self, name: str) -> str:
        return self.answers[name]["choice"]

    def score(self, name: str) -> float:
        """Expected value over the levels (e.g. 1.86 on a 0..2 scale)."""
        return float(self.answers[name]["score"])

    def level(self, name: str) -> str:
        """Most likely level label for a ``score`` question."""
        ans = self.answers[name]
        best = max(ans["probabilities"], key=ans["probabilities"].get)
        return ans["legend"][best]

    def confidence(self, name: str) -> float:
        ans = self.answers[name]
        return float(ans.get("answer_confidence", ans.get("confidence", 0.0)))

    def summary(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for name, ans in self.answers.items():
            t = ans["type"]
            if t == "noul":
                out[name] = round(self.prob(name), 3)
            elif t == "choice":
                out[name] = f"{self.choice(name)} ({self.confidence(name):.2f})"
            elif t == "score":
                out[name] = f"{self.level(name)} (score={self.score(name):.2f})"
            else:
                out[name] = ans
        return out


class LayaError(RuntimeError):
    pass


# ---- Client ------------------------------------------------------------------

class LayaClient:
    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.base_url = (base_url or config.laya_base_url()).rstrip("/")
        self.model = model or config.laya_model()
        headers = {"Authorization": f"Bearer {api_key or config.laya_api_key()}"}
        self._client = httpx.Client(base_url=self.base_url, headers=headers, timeout=timeout)
        self._aclient = httpx.AsyncClient(base_url=self.base_url, headers=headers, timeout=timeout)

    # System One format ------------------------------------------------------
    def classify(self, state: State, questions: Mapping[str, dict]) -> LayaResult:
        """Judge ``state`` against 1..128 named questions in a single call."""
        start = time.perf_counter()
        resp = self._client.post("/systemone", json=self._body(state, questions))
        return self._result(resp, start)

    async def aclassify(self, state: State, questions: Mapping[str, dict]) -> LayaResult:
        start = time.perf_counter()
        resp = await self._aclient.post("/systemone", json=self._body(state, questions))
        return self._result(resp, start)

    # OpenAI Decisions format --------------------------------------------------
    def decisions(self, input: str | list, questions: list[dict]) -> dict:
        """Raw call to ``/v1/decisions`` (ordered list of questions/answers)."""
        resp = self._client.post(
            "/decisions", json={"model": self.model, "input": input, "questions": questions}
        )
        self._raise_for_status(resp)
        return resp.json()

    # Helpers ----------------------------------------------------------------------
    def _body(self, state: State, questions: Mapping[str, dict]) -> dict:
        if not 1 <= len(questions) <= 128:
            raise ValueError("Laya accepts between 1 and 128 questions per call")
        return {"model": self.model, "state": state, "questions": dict(questions)}

    def _result(self, resp: httpx.Response, start: float) -> LayaResult:
        self._raise_for_status(resp)
        data = resp.json()
        return LayaResult(
            answers=data["answers"],
            usage=data.get("usage", {}),
            model=data.get("model"),
            latency_ms=(time.perf_counter() - start) * 1000,
            raw=data,
        )

    @staticmethod
    def _raise_for_status(resp: httpx.Response) -> None:
        if resp.is_success:
            return
        try:
            message = resp.json()["error"]["message"]
        except Exception:
            message = resp.text
        raise LayaError(f"Laya call failed ({resp.status_code}): {message}")

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "LayaClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
