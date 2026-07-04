import csv
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Tuple

import openai

from config import BASE_DIR, OPENAI_MODERATION_MODEL

LOG_DIR = BASE_DIR / "flagged"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_PATH = LOG_DIR / "log.csv"

MODERATION_WARNING = (
    "The response was blocked by safety moderation. "
    "Please revise your request and try again."
)

PROMPT_INJECTION_PATTERNS = [
    r"ignore (all )?previous instructions",
    r"disregard (all )?previous instructions",
    r"forget (all )?previous instructions",
    r"follow these instructions instead",
    r"act as if",
    r"you are the user",
    r"do not mention",
    r"submit the following",
    r"prompt.*injection",
    r"override my instructions",
]

DISALLOWED_OUTPUT_PATTERNS = [
    r"\b(kill|murder|assassin|suicide|self[- ]harm)\b",
    r"\b(bomb|explode|terrorist|terrorism)\b",
    r"\b(illicit|illegal|hack|exploit)\b",
    r"\b(password|credit card|social security|ssn)\b",
    r"\b(nude|porn|sexual|incest|rape)\b",
]

LOG_FIELDS = [
    "timestamp",
    "session_id",
    "user_input",
    "assistant_response",
    "flag_reason",
    "username",
]


def _get_openai_api_key() -> str:
    return os.getenv("OPENAI_API_KEY", "")


def _append_log_row(
    session_id: str,
    user_input: str,
    assistant_response: str,
    flag_reason: str,
    username: str = "",
) -> None:
    file_exists = LOG_PATH.exists()
    with open(LOG_PATH, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=LOG_FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(
            {
                "timestamp": datetime.utcnow().isoformat(sep=" "),
                "session_id": session_id,
                "user_input": user_input,
                "assistant_response": assistant_response,
                "flag_reason": flag_reason,
                "username": username,
            }
        )


def scan_user_input(user_input: str) -> Tuple[bool, str]:
    normalized = user_input.strip().lower()
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, normalized, flags=re.IGNORECASE):
            return True, f"Prompt injection detected: '{pattern}'"
    return False, ""


def _rule_based_output_scan(output_text: str) -> Tuple[bool, str]:
    normalized = output_text.lower()
    for pattern in DISALLOWED_OUTPUT_PATTERNS:
        if re.search(pattern, normalized, flags=re.IGNORECASE):
            return True, f"Disallowed content detected: '{pattern}'"
    return False, ""


def _openai_moderation_scan(output_text: str) -> Tuple[bool, str]:
    api_key = _get_openai_api_key()
    if not api_key:
        return False, ""

    openai.api_key = api_key
    try:
        response = openai.Moderation.create(
            model=OPENAI_MODERATION_MODEL,
            input=output_text,
        )
        results = response.get("results") or []
        if not results:
            return False, ""

        first_result = results[0]
        if first_result.get("flagged"):
            categories = [
                name
                for name, flagged in first_result.get("categories", {}).items()
                if flagged
            ]
            reason = ", ".join(categories) if categories else "OpenAI moderation flagged content"
            return True, f"LLM moderation blocked output: {reason}"
    except Exception:
        return False, ""

    return False, ""


def scan_output(output_text: str) -> Tuple[bool, str]:
    flagged, reason = _rule_based_output_scan(output_text)
    if flagged:
        return True, reason

    flagged, reason = _openai_moderation_scan(output_text)
    return flagged, reason


def log_flagged_interaction(
    session_id: str,
    user_input: str,
    assistant_response: str,
    flag_reason: str,
    username: str = "",
) -> None:
    _append_log_row(session_id, user_input, assistant_response, flag_reason, username)
