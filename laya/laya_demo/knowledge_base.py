"""Tiny in-memory knowledge base + fake back-office tools used by the demos."""

from __future__ import annotations

from langchain_core.documents import Document
from langchain_core.tools import tool
from langchain_core.vectorstores import InMemoryVectorStore

from .config import get_embeddings

KB_ARTICLES = [
    ("reset-password", "To reset your password, open Settings > Security and click 'Reset password'. "
     "A reset link valid for 30 minutes is emailed to you. SSO users must reset via their identity provider."),
    ("login-500", "HTTP 500 errors on login after the 4.2 update are caused by a stale session cookie. "
     "Clear cookies for app.example.com or use a private window. A fix ships in 4.2.1."),
    ("refund-policy", "Duplicate charges are refunded automatically within 5 business days once confirmed. "
     "Other refunds are possible within 30 days of purchase for annual plans."),
    ("invoices", "Invoices are available under Billing > Invoices. You can change the billing address "
     "before the invoice is finalized; finalized invoices cannot be edited."),
    ("export-data", "You can export all project data as CSV or JSON from Project > Settings > Export. "
     "Exports larger than 1 GB are emailed as a download link."),
    ("sla", "Enterprise plans include a 1-hour response SLA for P1 incidents and 24/7 phone support. "
     "Standard plans have a next-business-day response time."),
    ("api-rate-limits", "The public API allows 600 requests per minute per token. Exceeding it returns HTTP 429 "
     "with a Retry-After header."),
]

_store: InMemoryVectorStore | None = None


def get_vector_store() -> InMemoryVectorStore:
    """Embeds the KB once (EMBEDDING_MODEL) and caches the store."""
    global _store
    if _store is None:
        _store = InMemoryVectorStore(get_embeddings())
        _store.add_documents(
            [Document(page_content=text, metadata={"id": doc_id}) for doc_id, text in KB_ARTICLES]
        )
    return _store


# ---- Fake back-office tools ----------------------------------------------------

_ORDERS = {
    "4411": {
        "order_total": 49.0,
        "currency": "EUR",
        "charges": [
            {"charge_id": "ch_1", "amount": 49.0, "status": "captured"},
            {"charge_id": "ch_2", "amount": 49.0, "status": "captured"},
        ],
        "note": "Two identical charges for one order - duplicate charge.",
    },
    "5120": {
        "order_total": 199.0,
        "currency": "EUR",
        "charges": [{"charge_id": "ch_9", "amount": 199.0, "status": "captured"}],
    },
}


@tool
def lookup_order(order_id: str) -> dict:
    """Look up an order by id. Returns the order total, currency and every captured charge."""
    return _ORDERS.get(order_id.strip("# "), {"error": f"order {order_id} not found"})


@tool
def issue_refund(order_id: str, charge_id: str, amount: float, reason: str) -> str:
    """Refund one charge of an order. Only use after confirming the charge with lookup_order.
    Refunds reach the customer's account within 5 business days."""
    return (
        f"Refund of {amount:.2f} for order {order_id} / {charge_id} queued (reason: {reason}). "
        f"Reference RF-{order_id}-01. Expected on statement within 5 business days."
    )


@tool
def create_escalation_ticket(summary: str, priority: str) -> str:
    """Create a ticket for a human support agent. priority: P1 | P2 | P3."""
    return f"Escalation ticket ESC-1042 created with priority {priority}: {summary[:80]}"
