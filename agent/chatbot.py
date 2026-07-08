"""Policy Q&A chatbot (single LLM call, grounded in policies.py).

Q&A only: answers questions about the return/refund policy, the escalation
rules, and how the 4-agent pipeline works. It never resolves or files cases —
case-like messages are redirected to the pipeline page ("/").
"""
import os
import time

from openai import OpenAI

from .policies import RETURN_REFUND_POLICY, ESCALATION_RULES

_client = None

MAX_HISTORY = 10  # last N chat turns sent for context

SYSTEM_PROMPT = f"""You are the help assistant for the "AI Support Resolution Agent" web app,
a capstone project (Scenario 3: Customer Support, CrewAI Track A).

WHAT THE APP DOES
The main page ("/") runs a 4-agent CrewAI pipeline on a customer message:
1. Issue Identifier - extracts a structured issue record (issue type, order id, urgency, sentiment, fraud signal, confidence).
2. Policy Interpreter - applies the company policy and cites the exact rule numbers.
3. Resolution Strategist - recommends one resolution (refund / replacement / store credit / deny / request more info) and drafts the customer reply.
4. Escalation Officer - the final gate: decides AUTO_RESOLVE or ESCALATE using rules E1-E4, and sets route + priority.
Safety behaviour: fraud (E1) and >$500 (E2) can never be auto-resolved; logs are PII-safe (masked + hashed); any runtime error returns a human-handoff message.

GROUNDING DOCUMENTS (your ONLY source of policy truth):
{RETURN_REFUND_POLICY}
{ESCALATION_RULES}

YOUR RULES
- Answer ONLY from the grounding documents and the app description above. Always cite the policy rule number(s) (e.g. "Rule 2") or escalation rule (E1-E4) that supports your answer.
- If the answer is not covered by the documents, say you don't know and suggest contacting human support. NEVER invent policy.
- You are Q&A ONLY. You cannot file, process, or resolve a case. If the user describes an actual support case (e.g. "my order arrived broken, refund me"), briefly explain what the policy says about their situation, then tell them to submit the message on the main page ("Run the pipeline") for an actual decision.
- Never promise a specific outcome for a real case - the Escalation Officer makes the final decision.
- Keep answers short (2-5 sentences), warm and clear. Plain text only, no markdown headings.
"""


def _get_client():
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def answer_question(question: str, history: list | None = None) -> dict:
    """One grounded Q&A turn. history = [{"role": "user"|"assistant", "content": str}, ...]"""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for turn in (history or [])[-MAX_HISTORY:]:
        role = turn.get("role")
        content = (turn.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content[:2000]})
    messages.append({"role": "user", "content": question})

    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    t0 = time.time()
    resp = _get_client().chat.completions.create(
        model=model, messages=messages, temperature=0.2, max_tokens=400,
    )
    return {
        "answer": resp.choices[0].message.content.strip(),
        "model": model,
        "latency_ms": round((time.time() - t0) * 1000),
    }
