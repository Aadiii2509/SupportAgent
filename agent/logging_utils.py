"""PII-safe structured logging (capstone notebook Section 19 behaviour)."""
import datetime
import hashlib
import json
import os
import re

LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "runs_log.jsonl")


def mask_pii(text: str) -> str:
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[EMAIL]", text)
    text = re.sub(r"\b\d{12,19}\b", "[CARD]", text)   # cards before phones (16-digit runs)
    text = re.sub(r"\+?\d[\d\s().-]{7,}\d", "[PHONE]", text)
    text = re.sub(r"\b\d{1,5}\s+[A-Z][a-z]+\s+(Street|St|Ave|Avenue|Road|Rd|Lane|Ln)\b",
                  "[ADDRESS]", text)
    return text


def log_run(message: str, decision: str, latency_ms: int, model: str, error: str = None) -> dict:
    entry = {
        "ts": datetime.datetime.utcnow().isoformat(),
        "msg_hash": hashlib.sha256(message.encode()).hexdigest()[:12],
        "msg_masked": mask_pii(message)[:120],
        "model": model,
        "decision": decision,
        "latency_ms": latency_ms,
        "error": error,
    }
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return entry
