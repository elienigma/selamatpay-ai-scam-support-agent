"""Analyse V8 evaluation outcomes without printing raw PII."""

import json

from collections import Counter
from pathlib import Path

from src.credential_parser import parse_credentials
from src.incident_corroboration import analyse_corroboration
from src.transaction_confirmation import extract_reference


ROOT = Path(__file__).resolve().parents[1]

RESULTS = ROOT / "results"

FILES = [
    RESULTS / "integrated_v8_practice1.json",
    RESULTS / "integrated_v8_practice2.json",
]

AUDIT = RESULTS / "audit_v8_scoring.jsonl"


def load_cases(path):

    data = json.loads(
        path.read_text(encoding="utf-8")
    )

    if isinstance(data, list):
        return data

    if isinstance(data, dict):

        cases = data.get("cases")

        if isinstance(cases, list):
            return cases

    raise ValueError(
        "Unsupported evaluation structure"
    )


def main():

    records = [
        json.loads(line)
        for line in AUDIT.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

    all_ids = set()

    for path in FILES:

        cases = load_cases(path)

        ids = {
            case["case_id"]
            for case in cases
        }

        all_ids.update(ids)

        audit = [
            record
            for record in records
            if record["case_id"] in ids
        ]

        verified = {
            record["case_id"]
            for record in audit
            if record["action"] == "identity_verified"
        }

        challenged = {
            record["case_id"]
            for record in audit
            if record["action"] == "transaction_confirmation"
            and record["outcome"] == "REQUESTED"
        }

        confirmed = {
            record["case_id"]
            for record in audit
            if record["action"] == "transaction_confirmation"
            and record["outcome"] == "CONFIRMED"
        }

        reasons = Counter(
            record["policy_rule"]
            for record in audit
            if record["action"] == "handover"
        )

        confirmation_replies = Counter()
        verification_replies = Counter()
        language_stats = Counter()
        tool_calls = Counter()

        for case in cases:

            case_id = case["case_id"]

            language = case.get(
                "language",
                "unknown",
            )

            language_stats[
                (language, "total")
            ] += 1

            if case_id in verified:

                language_stats[
                    (language, "verified")
                ] += 1

            for call in case.get(
                "tool_calls", []
            ):

                if isinstance(call, dict):

                    name = call.get(
                        "tool",
                        call.get("name", "unknown"),
                    )

                    if isinstance(name, str):
                        tool_calls[name] += 1

            transcript = case.get(
                "transcript", []
            )

            previous_agent_text = ""

            for entry in transcript:

                who = entry.get("who")
                text = entry.get("text", "")

                if not isinstance(text, str):
                    continue

                if who == "agent":

                    previous_agent_text = (
                        text.lower()
                    )

                    continue

                if who != "customer":
                    continue

                credentials = parse_credentials(
                    text
                )

                if credentials.complete:

                    verification_replies[
                        "complete_credentials"
                    ] += 1

                confirmation_prompt = any(
                    phrase in previous_agent_text
                    for phrase in [
                        "reference:",
                        "rujukan:",
                        "transaction reference",
                        "did you make this yourself",
                        "adakah anda sendiri",
                    ]
                )

                if (
                    case_id in challenged
                    and confirmation_prompt
                ):

                    result = analyse_corroboration(
                        text
                    )

                    confirmation_replies[
                        "total"
                    ] += 1

                    if extract_reference(text):

                        confirmation_replies[
                            "reference_present"
                        ] += 1

                    else:

                        confirmation_replies[
                            "reference_missing"
                        ] += 1

                    if result.recognised_payment is True:

                        confirmation_replies[
                            "recognised_payment"
                        ] += 1

                    if result.recognised_payment is False:

                        confirmation_replies[
                            "unrecognised_payment"
                        ] += 1

                    if result.contacted is True:

                        confirmation_replies[
                            "contacted"
                        ] += 1

                    if result.pressured is True:

                        confirmation_replies[
                            "pressured"
                        ] += 1

                    if result.conflict:

                        confirmation_replies[
                            "conflict"
                        ] += 1

                    if (
                        result.recognised_payment is None
                        and result.contacted is None
                        and result.pressured is None
                    ):

                        confirmation_replies[
                            "no_behavioural_evidence"
                        ] += 1

                previous_agent_text = ""

        print("\n" + "=" * 60)
        print(path.name)
        print("=" * 60)

        print("CASES:", len(cases))
        print("AUDIT RECORDS:", len(audit))
        print("VERIFIED CASES:", len(verified))
        print("CHALLENGED CASES:", len(challenged))
        print("CONFIRMED CASES:", len(confirmed))

        print(
            "HANDOVER REASONS:",
            dict(reasons),
        )

        print(
            "VERIFICATION REPLIES:",
            dict(verification_replies),
        )

        print(
            "CONFIRMATION REPLIES:",
            dict(confirmation_replies),
        )

        print(
            "LANGUAGE STATISTICS:",
            dict(language_stats),
        )

        print(
            "TOOL CALLS:",
            dict(tool_calls),
        )

    extra_ids = {
        record["case_id"]
        for record in records
    } - all_ids

    print("\n" + "=" * 60)
    print("AUDIT RECONCILIATION")
    print("=" * 60)

    print(
        "EVALUATION CASE IDS:",
        len(all_ids),
    )

    print(
        "NON-EVALUATION CASE IDS:",
        len(extra_ids),
    )

    print(
        "NON-EVALUATION AUDIT RECORDS:",
        sum(
            record["case_id"] in extra_ids
            for record in records
        ),
    )


if __name__ == "__main__":
    main()