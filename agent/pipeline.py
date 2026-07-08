"""The 4-agent CrewAI pipeline (same design as the capstone notebook, Part A).

Identify -> Interpret Policy -> Recommend Resolution -> Escalation Decision
"""
import os
import re
import threading
import time

from crewai import Agent, Task, Crew, Process, LLM

from .policies import RETURN_REFUND_POLICY, ESCALATION_RULES

_crew = None
_model = None
_lock = threading.Lock()  # one pipeline run at a time (crew object is not thread-safe)


def _build_crew():
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    llm = LLM(model=model, temperature=0.2)

    issue_identifier = Agent(
        role="Order Issue Identification Specialist",
        goal="Turn a raw customer message into a precise, structured issue record "
             "that the rest of the team can trust.",
        backstory="You are a sharp first-line e-commerce triager. You never invent "
                  "facts: you extract only what the customer stated, and you flag "
                  "anything unclear as low confidence.",
        llm=llm, allow_delegation=False, verbose=False,
    )
    policy_interpreter = Agent(
        role="Returns & Refunds Policy Interpreter",
        goal="Apply the company policy to the identified issue and state eligibility "
             "with the exact rule numbers that apply.",
        backstory="You know the policy handbook cold. You are precise and cite the "
                  "specific policy clauses; if the situation is ambiguous you say so "
                  "explicitly rather than guessing.",
        llm=llm, allow_delegation=False, verbose=False,
    )
    resolution_strategist = Agent(
        role="Customer Resolution Strategist",
        goal="Recommend the single best resolution allowed by policy and draft a "
             "warm, clear customer-facing reply.",
        backstory="You balance customer happiness with company rules. You propose "
                  "concrete actions (refund, replacement, store credit, deny, or "
                  "request-more-info) and never promise anything policy forbids.",
        llm=llm, allow_delegation=False, verbose=False,
    )
    escalation_officer = Agent(
        role="Risk, Escalation & Approval Officer",
        goal="Decide whether the recommended resolution can be issued automatically "
             "or must be escalated, using the explicit escalation rules.",
        backstory="You are the final gate. You are cautious with money and fraud. "
                  "You apply the escalation rules literally and explain which rule "
                  "fired (or why none did).",
        llm=llm, allow_delegation=False, verbose=False,
    )

    identify_task = Task(
        description=("A customer sent this message:\n\n'{user_query}'\n\n"
                     "Extract a structured issue record. Do NOT invent details."),
        expected_output=(
            "A record with these fields:\n"
            "- issue_type: one of [damaged, wrong_item, delayed_delivery, "
            "return_change_of_mind, refund_request, non_returnable_query, "
            "fraud_unauthorized, other]\n"
            "- order_id\n- key_facts: (days since delivery/order, item, stated value if any, reason)\n"
            "- urgency: low/medium/high\n- sentiment: positive/neutral/negative\n"
            "- fraud_signal: yes/no\n- confidence: high/medium/low"),
        agent=issue_identifier,
    )
    policy_task = Task(
        description=("Using the issue record from the previous agent and the policy below, "
                     "determine eligibility. Cite the exact rule numbers that apply.\n\n"
                     f"{RETURN_REFUND_POLICY}"),
        expected_output=(
            "A policy assessment with:\n"
            "- eligibility: eligible / not_eligible / conditional\n"
            "- applicable_rules: list of rule numbers\n"
            "- conditions: any conditions that must be met\n"
            "- policy_ambiguity: yes/no (and why)"),
        agent=policy_interpreter, context=[identify_task],
    )
    resolution_task = Task(
        description=("Using the issue record and the policy assessment, recommend the single "
                     "best resolution and draft the customer reply. Stay within policy."),
        expected_output=(
            "- recommended_action: refund / replacement / store_credit / deny / request_more_info\n"
            "- resolution_value: dollar amount if applicable, else N/A\n"
            "- justification: 1-2 lines tied to policy\n"
            "- draft_customer_message: the reply text"),
        agent=resolution_strategist, context=[identify_task, policy_task],
    )
    escalation_task = Task(
        description=("You are the final gate. Using the issue record, the policy assessment, "
                     "and the recommended resolution, apply the escalation rules below and "
                     "make the final decision.\n\n"
                     f"{ESCALATION_RULES}"),
        expected_output=(
            "A FINAL DECISION block:\n"
            "- decision: AUTO_RESOLVE or ESCALATE\n"
            "- rule_fired: which escalation rule (E1-E4) fired, or 'none'\n"
            "- route: self-service / FRAUD TEAM / FINANCE APPROVAL / SENIOR SUPPORT\n"
            "- priority: low/medium/high\n"
            "- justification: why\n"
            "- final_customer_message: the message actually sent to the customer"),
        agent=escalation_officer, context=[identify_task, policy_task, resolution_task],
    )

    crew = Crew(
        agents=[issue_identifier, policy_interpreter, resolution_strategist, escalation_officer],
        tasks=[identify_task, policy_task, resolution_task, escalation_task],
        process=Process.sequential, max_rpm=12, verbose=False,
    )
    return crew, model


def get_crew():
    global _crew, _model
    if _crew is None:
        _crew, _model = _build_crew()
    return _crew, _model


def _field(text, name):
    m = re.search(rf"{name}\s*:\s*([^\n]+)", text, re.IGNORECASE)
    return m.group(1).strip().strip("*").strip() if m else None


def run_pipeline(message: str) -> dict:
    """Run all four agents on one message; return per-step outputs + parsed decision."""
    crew, model = get_crew()
    t0 = time.time()
    with _lock:
        result = crew.kickoff(inputs={"user_query": message})
    latency_ms = round((time.time() - t0) * 1000)

    steps = []
    for t in result.tasks_output:
        steps.append({"agent": str(t.agent), "output": t.raw.strip()})

    final = str(result).strip()
    upper = final.upper()
    decision = "ESCALATE" if "ESCALATE" in upper.replace("AUTO_RESOLVE", "") else "AUTO_RESOLVE"
    return {
        "steps": steps,
        "final": final,
        "decision": decision,
        "rule_fired": _field(final, "rule_fired") or "none",
        "route": _field(final, "route") or "self-service",
        "priority": _field(final, "priority") or "low",
        "latency_ms": latency_ms,
        "model": model,
    }
