import json
import pytest

from concurrent.futures import ThreadPoolExecutor

from src.audit import (
    AuditLog,
    AuditError,
    GENESIS,
    FIELDS,
    calculate_hash,
    sanitise_evidence,
)


@pytest.fixture
def audit(tmp_path):
    return AuditLog(tmp_path / "audit.jsonl")


def add_record(audit, case_id="C001"):
    return audit.append(
        case_id=case_id,
        actor="agent",
        action="policy_check",
        evidence={
            "verified": True,
            "risk_score": 3,
        },
        policy_rule="A-04",
        policy_version="1.0",
        model_version="gpt-4.1-mini",
        prompt_version="1.1",
        stage="shadow",
        confidence=0.95,
        outcome="PROPOSED",
    )


def test_empty_chain(audit):
    assert audit.verify()["ok"]


def test_append_record(audit):
    result = add_record(audit)

    assert len(result) == 64
    assert audit.path.exists()


def test_record_schema(audit):
    add_record(audit)

    record = json.loads(audit.export())

    assert set(record) == set(FIELDS)


def test_genesis_hash(audit):
    add_record(audit)

    record = json.loads(audit.export())

    assert record["prev_hash"] == GENESIS


def test_record_hash(audit):
    add_record(audit)

    record = json.loads(audit.export())

    assert record["hash"] == calculate_hash(record)


def test_hash_linking(audit):
    first_hash = add_record(audit)
    add_record(audit)

    records = [
        json.loads(line)
        for line in audit.export().splitlines()
    ]

    assert records[1]["prev_hash"] == first_hash


def test_valid_chain(audit):
    for _ in range(10):
        add_record(audit)

    result = audit.verify()

    assert result["ok"]
    assert result["records"] == 10


def test_tampering_detection(audit):
    add_record(audit)
    add_record(audit)

    records = [
        json.loads(line)
        for line in audit.export().splitlines()
    ]

    records[0]["outcome"] = "EXECUTED"

    audit.path.write_text(
        "\n".join(
            json.dumps(record)
            for record in records
        ) + "\n",
        encoding="utf-8",
    )

    result = audit.verify()

    assert not result["ok"]
    assert result["first_broken_record"] == 1


def test_deleted_middle_record(audit):
    for _ in range(3):
        add_record(audit)

    lines = audit.export().splitlines()

    audit.path.write_text(
        lines[0] + "\n" + lines[2] + "\n",
        encoding="utf-8",
    )

    assert not audit.verify()["ok"]


def test_corrupted_json(audit):
    add_record(audit)

    with audit.path.open(
        "a", encoding="utf-8"
    ) as file:
        file.write("invalid-json\n")

    result = audit.verify()

    assert not result["ok"]
    assert result["first_broken_record"] == 2


def test_case_filtered_export(audit):
    add_record(audit, "C001")
    add_record(audit, "C002")

    result = audit.export("C001")

    assert "C001" in result
    assert "C002" not in result


def test_evidence_privacy():
    result = sanitise_evidence({
        "email": "customer@example.com",
        "otp": "123456",
        "phone": "0123456789",
        "case_token": "private-token",
        "verified": True,
        "risk_score": 4,
    })

    assert result == {
        "verified": True,
        "risk_score": 4,
    }


def test_unapproved_evidence_string():
    result = sanitise_evidence({
        "risk_band": "customer@example.com"
    })

    assert result == {}


def test_broken_chain_blocks_append(audit):
    add_record(audit)

    audit.path.write_text(
        "invalid\n",
        encoding="utf-8",
    )

    with pytest.raises(AuditError):
        add_record(audit)

    assert audit.failed


def test_concurrent_audit_writes(audit):

    def write(index):
        return add_record(
            audit,
            f"C{index:03d}",
        )

    with ThreadPoolExecutor(
        max_workers=20
    ) as executor:

        hashes = list(
            executor.map(write, range(100))
        )

    assert len(set(hashes)) == 100
    assert audit.verify()["ok"]
    assert audit.verify()["records"] == 100


def test_chain_survives_restart(audit):
    add_record(audit)

    restarted = AuditLog(audit.path)

    add_record(restarted)

    assert restarted.verify()["ok"]
    assert restarted.verify()["records"] == 2


def test_write_failure(audit, monkeypatch):

    def fail(*args, **kwargs):
        raise OSError("Simulated disk failure")

    monkeypatch.setattr(
        "os.fsync",
        fail,
    )

    with pytest.raises(AuditError):
        add_record(audit)

    assert audit.failed


def test_failed_audit_remains_blocked(audit):
    audit.failed = True

    with pytest.raises(AuditError):
        add_record(audit)

def test_keyed_anchor_detects_complete_rehash(tmp_path, monkeypatch):
    import json
    from src.audit import AuditLog, calculate_hash
    monkeypatch.setenv("AUDIT_HMAC_KEY", "fictional-independent-key")
    audit = AuditLog(tmp_path/"anchored.jsonl")
    add_record(audit)
    records = [json.loads(line) for line in audit.path.read_text().splitlines()]
    records[0]["outcome"] = "FORGED"
    records[0]["hash"] = calculate_hash(records[0])
    audit.path.write_text("\n".join(json.dumps(r) for r in records)+"\n")
    assert not AuditLog(audit.path).verify()["ok"]
