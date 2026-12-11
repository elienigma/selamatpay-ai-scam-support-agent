"""Regressions for safe publication of reviewed demonstration assets."""

import hashlib
import json
from pathlib import Path

import pytest

from evals import prepare_submission as publication


@pytest.fixture
def package(tmp_path, monkeypatch):
    original_root = publication.ROOT
    root = tmp_path / "project"
    destination = tmp_path / "published"
    for name in (*publication.FILES, *publication.BINARY_FILES):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((original_root / name).read_bytes())
    for directory in publication.DIRECTORIES:
        (root / directory).mkdir(exist_ok=True)
    monkeypatch.setattr(publication, "ROOT", root)
    monkeypatch.setattr(publication, "DESTINATION", destination)
    return root, destination


def test_assets_and_manifest_match_lf_bytes(package):
    root, destination = package
    (root / "docs" / "line-endings.md").write_bytes(b"first\r\nsecond\r\n")
    (root / "src" / "README.md").write_bytes(b"Module documentation\r\n")
    publication.prepare()
    entries = json.loads((destination / "MANIFEST.json").read_text())
    paths = {entry["path"] for entry in entries}
    assert publication.BINARY_FILES <= paths
    assert "MANIFEST.json" not in paths
    assert (destination / "docs" / "line-endings.md").read_bytes() == b"first\nsecond\n"
    assert (destination / "src" / "README.md").read_bytes() == b"Module documentation\n"
    for entry in entries:
        assert hashlib.sha256((destination / entry["path"]).read_bytes()).hexdigest() == entry["sha256"]
    for name in publication.BINARY_FILES:
        assert (root / name).read_bytes() == (destination / name).read_bytes()


def test_missing_asset_preserves_previous_output(package):
    root, destination = package
    publication.prepare()
    previous = (destination / "docs" / "SelamatPay_AI_Demo.mp4").read_bytes()
    (root / "docs" / "screenshots" / publication.SCREENSHOTS[-1]).unlink()
    (root / "README.md").write_text("new draft")
    with pytest.raises(FileNotFoundError):
        publication.prepare()
    assert (destination / "docs" / "SelamatPay_AI_Demo.mp4").read_bytes() == previous
    assert (destination / "README.md").read_bytes() != b"new draft"


def test_private_payload_is_rejected_before_writes(package):
    root, destination = package
    (root / "docs" / ".env").write_text("PRIVATE_VALUE=synthetic")
    with pytest.raises(ValueError, match="Unexpected publication file"):
        publication.prepare()
    assert not destination.exists()


def test_existing_git_metadata_is_preserved(package):
    _, destination = package
    metadata = destination / ".git" / "config"
    metadata.parent.mkdir(parents=True)
    metadata.write_bytes(b"synthetic checkout metadata")
    publication.prepare()
    assert metadata.read_bytes() == b"synthetic checkout metadata"
