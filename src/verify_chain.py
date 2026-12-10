"""Independent audit hash-chain verification."""

import hashlib
import hmac
import json
import sys


GENESIS = "0" * 64

FIELDS = {
    "case_id", "time", "actor", "action",
    "evidence", "policy_rule", "policy_version",
    "model_version", "prompt_version", "stage",
    "confidence", "outcome", "prev_hash", "hash",
}


def first_broken_record(lines):
    previous = GENESIS

    for index, line in enumerate(lines, start=1):

        try:
            record = json.loads(line)

            if not isinstance(record, dict):
                return index

            if set(record) != FIELDS:
                return index

            if record["prev_hash"] != previous:
                return index

            stored_hash = record.pop("hash")

            payload = json.dumps(
                record,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")

            expected_hash = hashlib.sha256(
                payload
            ).hexdigest()

            if not isinstance(stored_hash, str):
                return index

            if not hmac.compare_digest(
                stored_hash,
                expected_hash,
            ):
                return index

            previous = stored_hash

        except (ValueError, TypeError, KeyError):
            return index

    return None


if __name__ == "__main__":

    if len(sys.argv) != 2:
        sys.exit(
            "usage: python verify_chain.py <audit.jsonl>"
        )

    try:
        with open(
            sys.argv[1], encoding="utf-8"
        ) as file:
            broken = first_broken_record(
                file.read().splitlines()
            )

    except (OSError, UnicodeError):
        print("BROKEN at record 1")
        sys.exit(1)

    print(
        "OK"
        if broken is None
        else f"BROKEN at record {broken}"
    )

    sys.exit(0 if broken is None else 1)
