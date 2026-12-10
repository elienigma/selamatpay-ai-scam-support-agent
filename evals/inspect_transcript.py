"""Inspect simulator transcript structure without exposing credentials."""

import json
from pathlib import Path
from collections import Counter


ROOT = Path(__file__).resolve().parent.parent

path = ROOT / "results" / "integrated_v1_practice1.json"

with path.open(encoding="utf-8") as file:
    data = json.load(file)

cases = data["cases"]

print("TOTAL CASES:", len(cases))

print(
    "LANGUAGES:",
    Counter(c.get("language") for c in cases),
)

print(
    "END REASONS:",
    Counter(c.get("end_reason") for c in cases),
)

for case in cases[:5]:

    transcript = case.get("transcript", [])

    print("\n" + "=" * 50)
    print("LANGUAGE:", case.get("language"))
    print("TURNS:", case.get("turns"))
    print("STATUS:", case.get("status"))
    print("TRANSCRIPT LENGTH:", len(transcript))

    verification = case.get("verification")

    if isinstance(verification, dict):
        print(
            "VERIFICATION FIELDS:",
            list(verification.keys()),
        )

    for index, entry in enumerate(transcript[:8], 1):

        if not isinstance(entry, dict):
            print(index, type(entry).__name__)
            continue

        print("ENTRY:", index)
        print("FIELDS:", list(entry.keys()))

        for key in ("role", "speaker", "sender", "actor"):
            value = entry.get(key)

            if value in {
                "user", "customer", "assistant",
                "agent", "system", "tool"
            }:
                print(key.upper() + ":", value)

        for key in ("text", "content", "message"):
            value = entry.get(key)

            if isinstance(value, str):
                print(
                    "MESSAGE LENGTH:",
                    len(value),
                )

                lower = value.lower()

                keywords = [
                    "otp", "code", "kod",
                    "email", "emel",
                    "amount", "jumlah",
                    "transaction", "transaksi",
                    "month", "bulan",
                    "payee", "penerima",
                ]

                print(
                    "KEYWORDS:",
                    [k for k in keywords if k in lower],
                )

                break

print("\nDIAGNOSTIC COMPLETE")
