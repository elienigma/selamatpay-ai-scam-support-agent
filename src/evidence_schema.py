"""Temporary schema-only simulator diagnostics."""

import json
import re
from pathlib import Path
from threading import RLock


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "results" / "live_evidence_schema.jsonl"

LOCK = RLock()
SEEN = set()

TARGET_TOOLS = {
    "get_profile",
    "get_transactions",
    "get_devices",
    "get_prior_cases",
    "get_open_alerts",
    "get_payee_risk",
}


def describe_schema(value, depth=0):

    if depth >= 6:
        return type(value).__name__

    if isinstance(value, dict):

        result = {}

        for key, item in sorted(value.items()):

            safe_key = (
                key
                if re.fullmatch(
                    r"[a-z_]{1,64}", key
                )
                else "[REDACTED_KEY]"
            )

            result[safe_key] = describe_schema(
                item,
                depth + 1,
            )

        return result

    if isinstance(value, list):

        unique = {}

        for item in value[:20]:

            schema = describe_schema(
                item,
                depth + 1,
            )

            fingerprint = json.dumps(
                schema,
                sort_keys=True,
            )

            unique[fingerprint] = schema

        return list(unique.values())

    return type(value).__name__


def capture_schema(tool_name, payload):

    if tool_name not in TARGET_TOOLS:
        return

    record = {
        "tool": tool_name,
        "schema": describe_schema(payload),
    }

    line = json.dumps(
        record,
        sort_keys=True,
        ensure_ascii=True,
    )

    with LOCK:

        if line in SEEN:
            return

        OUTPUT.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with OUTPUT.open(
            "a",
            encoding="utf-8",
        ) as file:

            file.write(line + "\n")

        SEEN.add(line)