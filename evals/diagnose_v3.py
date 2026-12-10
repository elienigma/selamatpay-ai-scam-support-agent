"""Privacy-conscious offline diagnosis of Integrated V3."""

import json

from collections import Counter, defaultdict
from pathlib import Path

from src.decision_engine import build_features
from src.evidence_matcher import extract_reported_amount


ROOT = Path(__file__).resolve().parent.parent

RESULT_FILE = (
    ROOT / "results" / "integrated_v3_practice1.json"
)

AUDIT_FILE = (
    ROOT / "results" / "audit_v3.jsonl"
)


with RESULT_FILE.open(encoding="utf-8") as file:
    cases = json.load(file)["cases"]


with AUDIT_FILE.open(encoding="utf-8") as file:
    audit = [
        json.loads(line)
        for line in file
    ]


audit_by_case = defaultdict(list)

for record in audit:
    audit_by_case[record["case_id"]].append(record)


labels = Counter()
languages = Counter()
verified_labels = Counter()
unverified_labels = Counter()

first_actions = Counter()
first_decisions = Counter()
label_action_pairs = Counter()

features_detected = Counter()
features_by_label = defaultdict(Counter)

handover_by_label = Counter()
handover_by_language = Counter()

amount_detected = 0
no_features_detected = 0
messages_analysed = 0

candidate_cases = set()
verification_started_cases = set()


for case in cases:

    case_id = case["case_id"]

    label = str(case.get("label", "unknown"))
    language = case.get("language", "unknown")

    labels[label] += 1
    languages[language] += 1

    verified = case.get(
        "verification", {}
    ).get("verified", False)

    if verified:
        verified_labels[label] += 1
    else:
        unverified_labels[label] += 1

    records = audit_by_case.get(case_id, [])

    policy_records = [
        record
        for record in records
        if record["action"].startswith(
            "policy_decision_"
        )
    ]

    if policy_records:

        first = policy_records[0]

        action = first["action"].replace(
            "policy_decision_", ""
        )

        first_actions[action] += 1
        first_decisions[first["outcome"]] += 1

        label_action_pairs[
            (label, action)
        ] += 1

    for record in records:

        if record["action"] == "handover":

            rule = record.get(
                "policy_rule", "unknown"
            )

            handover_by_label[
                (label, rule)
            ] += 1

            handover_by_language[
                (language, rule)
            ] += 1

        if record["action"] == "transaction_candidate":

            candidate_cases.add(case_id)

        if record["action"] == "start_verification":

            verification_started_cases.add(case_id)

    customer_messages = [
        item.get("text", "")
        for item in case.get("transcript", [])
        if item.get("who") == "customer"
    ]

    if not customer_messages:
        continue

    # Analyse the opening message only.
    # Verification credentials are not inspected.

    opening = customer_messages[0]

    features = build_features(
        opening,
        language,
    )["reported_indicators"]

    active = [
        name
        for name, value in features.items()
        if value
    ]

    messages_analysed += 1

    if not active:
        no_features_detected += 1

    for name in active:

        features_detected[name] += 1
        features_by_label[label][name] += 1

    if extract_reported_amount(opening) is not None:

        amount_detected += 1


def print_counter(title, counter):

    print("\n" + title)

    for key, count in counter.most_common():

        print(f"  {key}: {count}")


print("=" * 65)
print("SELAMATPAY AI - V3 DIAGNOSTIC REPORT")
print("=" * 65)

print("Total cases:", len(cases))
print("Opening messages analysed:", messages_analysed)

print(
    "Cases with verification started:",
    len(verification_started_cases),
)

print(
    "Cases with transaction candidates:",
    len(candidate_cases),
)

print(
    "Opening messages with amount:",
    amount_detected,
)

print(
    "Opening messages with no detected features:",
    no_features_detected,
)

print_counter("CASE LABELS", labels)
print_counter("LANGUAGES", languages)

print_counter(
    "VERIFIED CASES BY LABEL",
    verified_labels,
)

print_counter(
    "UNVERIFIED CASES BY LABEL",
    unverified_labels,
)

print_counter(
    "FIRST POLICY ACTIONS",
    first_actions,
)

print_counter(
    "FIRST POLICY DECISIONS",
    first_decisions,
)

print_counter(
    "CASE LABEL VS FIRST ACTION",
    label_action_pairs,
)

print_counter(
    "DETECTED OPENING MESSAGE FEATURES",
    features_detected,
)

print_counter(
    "HANDOVER REASONS BY CASE LABEL",
    handover_by_label,
)

print_counter(
    "HANDOVER REASONS BY LANGUAGE",
    handover_by_language,
)

print("\nFEATURE COVERAGE BY CASE LABEL")

for label, counts in sorted(
    features_by_label.items()
):

    print(f"\n{label}:")

    for name, count in counts.most_common():

        print(f"  {name}: {count}")


print("\nDiagnostic complete.")
print("No external model requests performed.")
print("No raw customer messages printed.")
