"""AI Support Resolution Agent — Flask GUI.

Usage:
    python run.py            # then open http://127.0.0.1:5000
Requires OPENAI_API_KEY in the environment or a .env file (live-only app).
"""
import os
import sys

from dotenv import load_dotenv
load_dotenv()

from flask import Flask, jsonify, render_template, request

from agent.policies import SAMPLE_CASES
from agent.logging_utils import log_run, mask_pii

if not os.environ.get("OPENAI_API_KEY"):
    sys.exit("ERROR: OPENAI_API_KEY not set. Copy .env.example to .env and add your key.")

app = Flask(__name__)

FALLBACK_MSG = ("We're sorry - our automated assistant hit a technical issue. Your request "
                "has been logged and a human support agent will follow up within one business day.")


@app.get("/")
def index():
    return render_template("index.html", samples=SAMPLE_CASES)


SUGGESTED_QUESTIONS = [
    "What is the return window?",
    "Can I return a gift card or software key?",
    "My item arrived damaged — what am I entitled to?",
    "Why do refunds above $500 need approval?",
    "When does a case get escalated instead of auto-resolved?",
    "How does the 4-agent pipeline work?",
]


@app.get("/chat")
def chat_page():
    return render_template("chat.html", questions=SUGGESTED_QUESTIONS)


@app.post("/api/chat")
def chat_api():
    data = request.get_json(silent=True) or {}
    question = (data.get("message") or "").strip()
    history = data.get("history") or []
    if not question:
        return jsonify({"error": "Please type a question."}), 400
    if len(question) > 2000:
        return jsonify({"error": "Question too long (2000 characters max)."}), 400

    from agent.chatbot import answer_question
    try:
        result = answer_question(question, history)
    except Exception as exc:
        log_run(question, "CHAT_FALLBACK", 0, os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
                error=type(exc).__name__)
        return jsonify({"error": FALLBACK_MSG, "detail": type(exc).__name__}), 502

    log_run(question, "CHAT_ANSWER", result["latency_ms"], result["model"])
    return jsonify(result)


@app.post("/api/resolve")
def resolve():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Please enter a customer message."}), 400
    if len(message) > 2000:
        return jsonify({"error": "Message too long (2000 characters max)."}), 400

    from agent.pipeline import run_pipeline  # lazy: crew built on first request
    try:
        result = run_pipeline(message)
    except Exception as exc:  # graceful failure -> human handoff, never a stack trace
        log_run(message, "FALLBACK_HUMAN", 0, os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
                error=type(exc).__name__)
        return jsonify({"error": FALLBACK_MSG, "detail": type(exc).__name__}), 502

    entry = log_run(message, result["decision"], result["latency_ms"], result["model"])
    result["log_entry"] = entry
    result["masked_message"] = mask_pii(message)
    return jsonify(result)


if __name__ == "__main__":
    print("AI Support Resolution Agent -> http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
