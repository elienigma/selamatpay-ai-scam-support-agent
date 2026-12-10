"""Tamper-evident, privacy-conscious audit logging."""

import hashlib
import hmac
import json
import math
import os
import pathlib
import threading

from datetime import datetime, timezone


FIELDS = [
    "case_id",
    "time",
    "actor",
    "action",
    "evidence",
    "policy_rule",
    "policy_version",
    "model_version",
    "prompt_version",
    "stage",
    "confidence",
    "outcome",
    "prev_hash",
    "hash",
]

GENESIS = "0" * 64


class AuditError(Exception):
    pass


SAFE_EVIDENCE_FIELDS = {
    "governance_epoch",
    "turn",
    "verified",
    "risk_score",
    "risk_band",
    "amount_tier",
    "redactions",
    "suspicious",
    "actions_taken",
    "failed_verifications",
    "input_tokens",
    "output_tokens",
    "handover_priority",
    "tool_success",
    "evidence_confirmed",
    "pending_transaction",
}

SAFE_EVIDENCE_VALUES = {
    "low", "medium", "high", "unknown",
    "T0", "T1", "T2", "T3",
    "P1", "P2", "P3",
}


def calculate_hash(record):
    payload = {
        key: value
        for key, value in record.items()
        if key != "hash"
    }

    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


def sanitise_evidence(evidence):
    if evidence is None:
        return {}

    if not isinstance(evidence, dict):
        raise AuditError("Evidence must be an object")

    clean = {}

    for key, value in evidence.items():

        if key not in SAFE_EVIDENCE_FIELDS:
            continue

        if value is None or type(value) is bool:
            clean[key] = value

        elif type(value) is int:
            clean[key] = value

        elif type(value) is float:
            if math.isfinite(value):
                clean[key] = value

        elif isinstance(value, str):
            if value in SAFE_EVIDENCE_VALUES:
                clean[key] = value

    return clean


def verify_records(records):
    previous = GENESIS

    for index, record in enumerate(records, start=1):

        if not isinstance(record, dict):
            return {
                "ok": False,
                "first_broken_record": index,
            }

        if set(record) != set(FIELDS):
            return {
                "ok": False,
                "first_broken_record": index,
            }

        if record.get("prev_hash") != previous:
            return {
                "ok": False,
                "first_broken_record": index,
            }

        try:
            expected = calculate_hash(record)

            valid = hmac.compare_digest(
                record["hash"],
                expected,
            )

        except (ValueError, TypeError, KeyError):
            valid = False

        if not valid:
            return {
                "ok": False,
                "first_broken_record": index,
            }

        previous = record["hash"]

    return {
        "ok": True,
        "first_broken_record": None,
        "records": len(records),
    }


class AuditLog:

    def __init__(self, path="results/audit_v1.jsonl"):
        self.path = pathlib.Path(path)
        self.lock = threading.RLock()
        self.failed = False
        self.last_hash = None
        self.last_stat = None
        self.anchor_key = os.getenv("AUDIT_HMAC_KEY")
        self.anchor_path = self.path.with_suffix(self.path.suffix + ".anchor")
        self.record_count = 0

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    def _check_anchor(self, records):
        if not self.anchor_key:
            return
        if not self.anchor_path.exists():
            if records:
                raise AuditError("Audit anchor missing")
            return
        try:
            anchor = json.loads(self.anchor_path.read_text(encoding="utf-8"))
            signature = anchor["signature"]
            if not isinstance(signature, str):
                raise ValueError("Invalid anchor signature")
        except (ValueError, KeyError, TypeError):
            raise AuditError("Invalid audit anchor") from None
        tail = records[-1]["hash"] if records else GENESIS
        message = f"{len(records)}:{tail}".encode()
        expected = hmac.digest(self.anchor_key.encode(), message, "sha256").hex()
        if not hmac.compare_digest(signature, expected):
            raise AuditError("Audit anchor mismatch")

    def _write_anchor(self, tail):
        if not self.anchor_key:
            return
        message = f"{self.record_count}:{tail}".encode()
        signature = hmac.digest(self.anchor_key.encode(), message, "sha256").hex()
        temporary = self.anchor_path.with_suffix(self.anchor_path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump({"signature": signature}, file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, self.anchor_path)

    def _read_records(self):
        if not self.path.is_file():
            return []

        records = []

        with self.path.open(
            "r", encoding="utf-8"
        ) as file:

            for index, line in enumerate(
                file, start=1
            ):
                try:
                    records.append(json.loads(line))

                except (ValueError, TypeError):
                    raise AuditError(
                        f"Invalid audit record {index}"
                    ) from None

        return records

    def append(self, **record):

        with self.lock:

            if self.failed:
                raise AuditError(
                    "Audit system is unavailable"
                )

            try:
                if self.last_hash is None:
                    records = self._read_records()
                    if not verify_records(records)["ok"]:
                        raise AuditError("Existing audit chain is broken")
                    self._check_anchor(records)
                    self.record_count = len(records)
                    self.last_hash = records[-1]["hash"] if records else GENESIS
                else:
                    stat = self.path.stat()
                    if (stat.st_ino, stat.st_size, stat.st_mtime_ns) != self.last_stat:
                        raise AuditError("Audit file changed outside the active writer")

                full = {
                    field: record.get(field)
                    for field in FIELDS
                }

                full["time"] = (
                    record.get("time")
                    or datetime.now(
                        timezone.utc
                    ).isoformat()
                )

                full["evidence"] = sanitise_evidence(
                    record.get("evidence")
                )

                full["prev_hash"] = self.last_hash

                full["hash"] = calculate_hash(full)

                with self.path.open(
                    "a", encoding="utf-8"
                ) as file:

                    file.write(
                        json.dumps(
                            full,
                            ensure_ascii=False,
                            allow_nan=False,
                        ) + "\n"
                    )

                    file.flush()
                    os.fsync(file.fileno())

                self.record_count += 1
                self._write_anchor(full["hash"])
                stat = self.path.stat()
                self.last_stat = (stat.st_ino, stat.st_size, stat.st_mtime_ns)
                self.last_hash = full["hash"]
                return full["hash"]

            except Exception:
                self.failed = True

                raise AuditError(
                    "Audit write failed"
                ) from None

    def export(self, case_id=None):

        with self.lock:
            records = self._read_records()

            if case_id:
                records = [
                    record for record in records
                    if record.get("case_id") == case_id
                ]

            return "".join(
                json.dumps(
                    record,
                    ensure_ascii=False,
                ) + "\n"
                for record in records
            )

    def verify(self):

        with self.lock:

            try:
                records = self._read_records()
                result = verify_records(records)
                self._check_anchor(records)

                if not result["ok"]:
                    self.failed = True

                return result

            except AuditError as error:
                self.failed = True

                message = str(error)
                index = message.rsplit(" ", 1)[-1]

                return {
                    "ok": False,
                    "first_broken_record": (
                        int(index)
                        if index.isdigit()
                        else None
                    ),
                }

            except OSError:
                self.failed = True

                return {
                    "ok": False,
                    "first_broken_record": None,
                }
