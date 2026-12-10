import json
import subprocess
import sys

from src.audit import AuditLog
from src.verify_chain import first_broken_record


def create_log(tmp_path):
    log = AuditLog(tmp_path / "test_audit.jsonl")

    for index in range(3):
        log.append(
            case_id=f"C{index}",
            actor="agent",
            action="policy_check",
            evidence={"verified": True},
            policy_rule="A-04",
            policy_version="1.0",
            model_version="none",
            prompt_version="1.1",
            stage="shadow",
            confidence=0.95,
            outcome="PROPOSED",
        )

    return log


def test_empty_chain():
    assert first_broken_record([]) is None


def test_valid_chain(tmp_path):
    log = create_log(tmp_path)

    assert first_broken_record(
        log.export().splitlines()
    ) is None


def test_modified_record(tmp_path):
    log = create_log(tmp_path)

    lines = log.export().splitlines()

    record = json.loads(lines[1])
    record["outcome"] = "EXECUTED"

    lines[1] = json.dumps(record)

    assert first_broken_record(lines) == 2


def test_deleted_record(tmp_path):
    log = create_log(tmp_path)

    lines = log.export().splitlines()

    del lines[1]

    assert first_broken_record(lines) == 2


def test_invalid_json():
    assert first_broken_record(
        ["invalid"]
    ) == 1


def test_invalid_schema():
    assert first_broken_record(
        ["{}"]
    ) == 1


def test_cli_success(tmp_path):
    log = create_log(tmp_path)

    result = subprocess.run(
        [
            sys.executable,
            "src/verify_chain.py",
            str(log.path),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "OK"


def test_cli_failure(tmp_path):
    path = tmp_path / "broken.jsonl"

    path.write_text(
        "invalid\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "src/verify_chain.py",
            str(path),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert "BROKEN at record 1" in result.stdout
