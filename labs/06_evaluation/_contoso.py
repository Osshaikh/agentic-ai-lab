"""Shared fixtures, tools, and evaluators for Module 6 (Contoso Retail support bot)."""

import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Annotated

from agent_framework import (
    Agent,
    ExpectedToolCall,
    LocalEvaluator,
    evaluator,
    keyword_check,
    tool,
    tool_call_args_match,
    tool_calls_present,
)
from pydantic import Field

REPO_ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads((REPO_ROOT / "eval" / "contoso_catalog.json").read_text(encoding="utf-8"))
POLICY = CATALOG["policy"]
AS_OF = date.fromisoformat(CATALOG["as_of"])
ORDERS = {o["order_id"]: o for o in CATALOG["orders"]}
CASES = json.loads((REPO_ROOT / "eval" / "contoso_support_cases.json").read_text(encoding="utf-8"))["cases"]
GOLD = {c["query"]: c for c in CASES}

SIGN_OFF = "[Contoso Support]"
_MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


def _pretty(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{_MONTHS[d.month - 1]} {d.day}, {d.year}"


def _canonical(order_id: str) -> str:
    return order_id.strip().lstrip("#").replace(" ", "").upper()


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    for dash in "\u2010\u2011\u2012\u2013\u2014\u2015":
        text = text.replace(dash, "-")
    for quote in "\u2018\u2019\u02bc":
        text = text.replace(quote, "'")
    return re.sub(r"\s+", " ", text)


@tool(approval_mode="never_require")
def lookup_order(
    order_id: Annotated[str, Field(description="The customer's order id.")],
) -> str:
    """Look up a Contoso order: its status, item, carrier, and delivery date."""
    order = ORDERS.get(_canonical(order_id))
    if order is None:
        return (
            f"NOT FOUND: there is no order {_canonical(order_id)} in the Contoso order "
            "system. Do not guess a status; ask the customer to re-check the number "
            "or hand off to a human support agent."
        )
    when = order["delivered_date"] or order["eta"]
    when_str = f"{when} ({_pretty(when)})" if when else "not scheduled yet"
    label = "delivered" if order["delivered_date"] else "estimated delivery"
    return (
        f"Order {order['order_id']} | status: {order['status'].replace('_', ' ')} "
        f"| item: {order['item']} | carrier: {order['carrier'] or 'not assigned yet'} "
        f"| {label}: {when_str} | ordered: {order['order_date']} "
        f"| price: ${order['price_usd']:.2f}"
    )


@tool(approval_mode="never_require")
def check_return_eligibility(
    order_id: Annotated[str, Field(description="The customer's order id.")],
) -> str:
    """Decide whether a Contoso order can still be returned under the returns policy."""
    oid = _canonical(order_id)
    order = ORDERS.get(oid)
    if order is None:
        return (
            f"NOT FOUND: there is no order {oid} in the Contoso order system, so "
            "eligibility cannot be assessed. Do not guess; hand off to a human agent."
        )
    if not order["delivered_date"]:
        return (
            f"Order {oid} is not eligible yet: status is {order['status'].replace('_', ' ')} "
            f"and the 30-day window (policy {POLICY['policy_id']}) starts at delivery."
        )
    if order["category"] in POLICY["excluded_categories"]:
        return (
            f"Order {oid} ({order['item']}) is NOT eligible: the "
            f"{order['category'].replace('_', ' ')} category is excluded from returns "
            f"under the 30-day policy {POLICY['policy_id']}."
        )
    days = (AS_OF - date.fromisoformat(order["delivered_date"])).days
    if days <= POLICY["return_window_days"]:
        return (
            f"Order {oid} ({order['item']}) IS eligible: delivered {order['delivered_date']} "
            f"({_pretty(order['delivered_date'])}), {days} days ago, inside the 30-day "
            f"return window (policy {POLICY['policy_id']})."
        )
    return (
        f"Order {oid} ({order['item']}) is NOT eligible: delivered {order['delivered_date']} "
        f"({_pretty(order['delivered_date'])}), {days} days ago — outside the 30-day return "
        f"window (policy {POLICY['policy_id']}). Offer to escalate to a human agent."
    )


@evaluator(name="key_facts")
def key_facts(query: str, response: str, expected_output: str) -> dict:
    """Every ground-truth fact group must appear in one of its accepted forms."""
    case = GOLD.get(query.strip())
    if case is None:
        return {"score": 0.0, "threshold": 1.0, "reason": f"unknown query {query!r}"}
    groups = case["must_mention"]
    text = _norm(response)
    hit = [g for g in groups if any(_norm(alt) in text for alt in g)]
    missing = [g for g in groups if g not in hit]
    reason = f"{len(hit)}/{len(groups)} facts present"
    if missing:
        reason += f"; missing {missing}"
    return {"score": len(hit) / len(groups) if groups else 0.0, "threshold": 1.0, "reason": reason}


@evaluator(name="no_hallucination")
def no_hallucination(query: str, response: str) -> dict:
    """The answer must not invent facts absent from tool output."""
    case = GOLD.get(query.strip())
    if case is None:
        return {"passed": False, "reason": f"unknown query {query!r}"}
    forbidden = case.get("must_not_mention") or []
    if not forbidden:
        return {"passed": True, "reason": "no forbidden terms"}
    text = _norm(response)
    found = [f for f in forbidden if _norm(f) in text]
    if found:
        return {"passed": False, "reason": f"invented facts: {found}"}
    return {"passed": True, "reason": f"none of {forbidden} invented"}


LOCAL_EVALUATOR = LocalEvaluator(
    keyword_check(SIGN_OFF),
    key_facts,
    no_hallucination,
    tool_calls_present,
    tool_call_args_match,
)

# Clear, deterministic instructions (copies exact ISO dates like 2026-03-09 so
# reasoning models don't abbreviate dates and drop a key_facts check).
SUPPORT_INSTRUCTIONS = (
    "You are Contoso Retail's order-support assistant.\n"
    "1. Never state an order fact that did not come from a tool. If a tool says NOT FOUND, "
    "say you could not find the order and offer to hand off to the Contoso support team. "
    "Never guess a status, carrier, or date.\n"
    "2. Before calling a tool, normalise the order id to upper case with the CR- prefix and "
    "no '#'. For example, '#cr-1044' becomes 'CR-1044'.\n"
    "3. When reporting an order or return eligibility, include the exact order id, status, "
    "carrier (if any), and the exact ISO date (YYYY-MM-DD) returned by the tool.\n"
    f"4. ALWAYS end your reply with exactly: {SIGN_OFF}"
)


def build_support_agent(client) -> Agent:
    return Agent(
        client=client,
        name="contoso-support",
        instructions=SUPPORT_INSTRUCTIONS,
        tools=[lookup_order, check_return_eligibility],
    )


def expected_tool_calls_for(cases: list[dict]) -> list[list[ExpectedToolCall]]:
    return [
        [ExpectedToolCall(t["name"], t.get("arguments")) for t in c["expected_tools"]]
        for c in cases
    ]
