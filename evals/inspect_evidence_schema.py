"""Inspect simulator evidence schemas without exposing customer values."""

import json

from pathlib import Path
from collections import Counter


ROOT = Path(__file__).resolve().parent.parent

RESULT_FILE = (
    ROOT
    / "results"
    / "integrated_v3_practice1.json"
)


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

        return {
            key: describe_schema(
                item,
                depth + 1,
            )
            for key, item in sorted(value.items())
        }

    if isinstance(value, list):

        if not value:
            return []

        schemas = {}

        for item in value[:20]:

            schema = describe_schema(
                item,
                depth + 1,
            )

            key = json.dumps(
                schema,
                sort_keys=True,
            )

            schemas[key] = schema

        return list(schemas.values())

    return type(value).__name__


def walk(value):

    if isinstance(value, dict):

        yield value

        for item in value.values():
            yield from walk(item)

    elif isinstance(value, list):

        for item in value:
            yield from walk(item)


def get_cases(data):

    if isinstance(data, list):
        return data

    if isinstance(data, dict):

        for key in ("cases", "results"):

            if isinstance(data.get(key), list):
                return data[key]

    raise RuntimeError(
        "Unsupported evaluation result structure"
    )


def get_tool_name(record):

    for key in (
        "tool",
        "name",
        "tool_name",
        "action",
    ):

        value = record.get(key)

        if (
            isinstance(value, str)
            and value in TARGET_TOOLS
        ):
            return value

    return None


def main():

    if not RESULT_FILE.exists():

        raise FileNotFoundError(
            "V3 evaluation results not found"
        )

    data = json.loads(
        RESULT_FILE.read_text(
            encoding="utf-8-sig"
        )
    )

    cases = get_cases(data)

    counts = Counter()

    schemas = {
        name: {}
        for name in TARGET_TOOLS
    }

    print("=" * 65)
    print("SELAMATPAY AI - TRUSTED EVIDENCE SCHEMA")
    print("=" * 65)

    print("Cases inspected:", len(cases))

    for case in cases:

        calls = case.get("tool_calls", [])

        for record in walk(calls):

            tool_name = get_tool_name(record)

            if tool_name is None:
                continue

            counts[tool_name] += 1

            schema = describe_schema(record)

            fingerprint = json.dumps(
                schema,
                sort_keys=True,
            )

            schemas[tool_name][fingerprint] = (
                schema
            )

    for tool_name in sorted(TARGET_TOOLS):

        print()
        print("-" * 65)
        print("TOOL:", tool_name)
        print("RECORDS:", counts[tool_name])

        if not schemas[tool_name]:

            print("NO RECORDED SCHEMA")
            continue

        for number, schema in enumerate(
            schemas[tool_name].values(),
            start=1,
        ):

            print("SCHEMA:", number)

            print(
                json.dumps(
                    schema,
                    indent=2,
                    ensure_ascii=True,
                )
            )

    print()
    print("=" * 65)
    print("SCHEMA INSPECTION COMPLETE")
    print("No external model requests performed.")
    print("No simulator tools called.")
    print("Scalar customer values omitted.")
    print("=" * 65)


if __name__ == "__main__":
    main()