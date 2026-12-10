"""Evaluate parser compatibility without exposing credentials."""

import json

from collections import Counter
from pathlib import Path

from src.credential_parser import parse_credentials


ROOT = Path(__file__).resolve().parent.parent

path = ROOT / "results" / "integrated_v1_practice1.json"

data = json.loads(path.read_text(encoding="utf-8"))

stats = Counter()
languages = Counter()
complete_languages = Counter()

for case in data["cases"]:

    language = case.get("language", "unknown")
    case_complete = False

    for entry in case.get("transcript", []):

        if entry.get("who") != "customer":
            continue

        result = parse_credentials(
            entry.get("text", "")
        )

        stats["customer_messages"] += 1

        if result.otp:
            stats["otp_detected"] += 1

        if result.conflict:
            stats["conflicts"] += 1

        if result.complete:
            stats["complete_messages"] += 1
            case_complete = True

        for key in result.answers:
            stats[f"field_{key}"] += 1

    languages[language] += 1

    if case_complete:
        complete_languages[language] += 1


print("PARSER DIAGNOSTICS")

for key, value in sorted(stats.items()):
    print(f"{key}: {value}")

print("\nCASE COVERAGE")

for language, total in languages.items():

    complete = complete_languages[language]

    print(
        f"{language}: {complete}/{total} "
        f"({complete / total * 100:.2f}%)"
    )

print(
    "\nTOTAL CASES WITH COMPLETE CREDENTIALS:",
    sum(complete_languages.values()),
)

print("DIAGNOSTIC COMPLETE")
