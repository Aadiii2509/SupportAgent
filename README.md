# AI Support Resolution Agent — Web App

A Flask GUI for the capstone's 4-agent CrewAI customer-support pipeline.
Type a customer message and watch the handoff chain live:

**Issue Identifier → Policy Interpreter → Resolution Strategist → Escalation Officer**

The final gate returns an auditable **AUTO_RESOLVE / ESCALATE** decision with the
escalation rule that fired (E1 fraud · E2 >$500 · E3 repeat/anger · E4 ambiguity),
the route, priority, and the customer-facing reply.

![stack](https://img.shields.io/badge/stack-Flask%20%2B%20CrewAI%20%2B%20OpenAI-6d7fd4)

## Quickstart (local virtual environment)

```bash
git clone https://github.com/<you>/SupportResolutionAgent.git
cd SupportResolutionAgent

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # then edit .env and paste your OpenAI key
python run.py                      # open http://127.0.0.1:5000
```

> This is a **live-only** app: it exits at startup with a clear message if
> `OPENAI_API_KEY` is missing. Each case makes ~4 LLM calls (20–60 s at the
> default `max_rpm` throttle).

## Project layout

```
SupportResolutionAgent/
├── run.py                  # Flask entry point + /api/resolve endpoint
├── agent/
│   ├── policies.py         # policy text + escalation rules (single auditable source)
│   ├── pipeline.py         # CrewAI agents, tasks, crew, run_pipeline()
│   └── logging_utils.py    # PII-safe JSONL logging (masking + hashing)
├── templates/index.html    # claymorphic single-page GUI
├── static/style.css        # design system (matches the project explainer)
├── static/app.js           # pipeline animation + API calls
├── requirements.txt
├── .env.example            # key template — real .env is git-ignored
└── .gitignore
```

## Safety behaviour (Scenario 3 requirements)

- **Escalation gate**: fraud and >$500 cases can never be auto-resolved (rules E1/E2).
- **No fabricated policy**: agents cite policy clause numbers; ambiguity escalates (E4, with the post-evaluation clarification).
- **PII-safe logs**: `runs_log.jsonl` stores a SHA-256 hash plus a masked message
  (emails/phones/cards/addresses redacted) — never raw personal data. The log file is git-ignored.
- **Graceful failure**: any runtime error returns a human-handoff message, never a stack trace.

## Publish to GitHub

```bash
git init && git add . && git commit -m "AI Support Resolution Agent web app"
git branch -M main
git remote add origin https://github.com/<you>/SupportResolutionAgent.git
git push -u origin main
```

`.gitignore` excludes `.env`, virtualenvs and logs, so **your key is never committed**.

---
Part of the Agentic AI capstone by **Aditya Bansal** — see the parent folder for the
notebook, evaluation report and other deliverables.
