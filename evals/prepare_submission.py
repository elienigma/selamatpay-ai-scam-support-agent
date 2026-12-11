"""Prepare reviewed publication files without runtime state or simulator data."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "results" / "publication_ready"
SECRET = re.compile(r"sk-[A-Za-z0-9_-]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
DIRECTORIES = {
    "src": {".py", ".md"}, "tests": {".py", ".md"}, "evals": {".py", ".md"}, "policy": {".yaml"},
    "prompts": {".md", ".txt", ".yaml"}, "docs": {".md", ".svg"},
}
FILES = (
    "README.md", "requirements.txt", "pytest.ini", ".gitignore", ".gitattributes",
    ".env.example", "LICENSE", "eli_edwin_capstone4.txt",
)
SCREENSHOTS = (
    "01-introduction.png", "02-architecture.png", "03-connectivity.png",
    "04-chat-turn-1.png", "05-investigation.png", "06-decision.png",
    "07-staff-console.png", "08-attacker-refusal.png", "09-audit.png",
    "10-dashboard.png", "11-evaluation.png", "12-validation.png",
    "13-approved-policy.png", "14-verified-investigation.png",
)
BINARY_FILES = {
    "docs/architecture.png", "docs/SelamatPay_AI_Demo.mp4",
    *(f"docs/screenshots/{name}" for name in SCREENSHOTS),
}


def publication_bytes(source):
    """Validate input and normalize text to Git's LF representation."""
    relative = source.relative_to(ROOT).as_posix()
    if source.is_symlink():
        raise ValueError(f"Unexpected symbolic link: {relative}")
    data = source.read_bytes()
    if relative in BINARY_FILES:
        if source.suffix == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Invalid PNG file: {relative}")
        if source.suffix == ".mp4" and (data[4:8] != b"ftyp" or len(data) >= 10_000_000):
            raise ValueError(f"Invalid or oversized MP4: {relative}")
        return data
    allowed = DIRECTORIES.get(source.relative_to(ROOT).parts[0], set())
    if relative not in FILES and source.suffix not in allowed:
        raise ValueError(f"Unexpected publication file: {relative}")
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    if SECRET.search(text):
        raise ValueError(f"Possible credential in {relative}")
    return text.encode("utf-8")


def prepare():
    if ROOT.resolve() == DESTINATION.resolve():
        raise ValueError("Publication destination must be separate from its source")
    sources = {ROOT / name for name in FILES}
    for directory in DIRECTORIES:
        sources.update(
            p for p in (ROOT / directory).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        )
    sources.update(ROOT / name for name in BINARY_FILES)
    # Validate all input before overwriting destination files.
    payloads = {
        p.relative_to(ROOT).as_posix(): publication_bytes(p)
        for p in sorted(sources)
    }
    if DESTINATION.exists():
        unexpected = {
            p.relative_to(DESTINATION).as_posix()
            for p in DESTINATION.rglob("*")
            if p.is_file()
            and ".git" not in p.relative_to(DESTINATION).parts
            and "__pycache__" not in p.relative_to(DESTINATION).parts
            and ".pytest_cache" not in p.relative_to(DESTINATION).parts
        } - set(payloads) - {"MANIFEST.json"}
        if unexpected:
            raise ValueError(f"Unexpected publication files: {sorted(unexpected)}")
    manifest = []
    for relative in payloads:
        target = DESTINATION / relative
        if not target.resolve().is_relative_to(DESTINATION.resolve()):
            raise ValueError(f"Publication target escapes destination: {relative}")
    for relative, data in sorted(payloads.items()):
        target = DESTINATION / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink():
            raise ValueError(f"Unexpected destination symbolic link: {relative}")
        target.write_bytes(data)
        manifest.append({"path": relative, "sha256": hashlib.sha256(data).hexdigest()})
    (DESTINATION / "MANIFEST.json").write_bytes(
        (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    )
    print(f"Prepared {len(manifest)} files, including the video and 14 screenshots")
    print(f"Destination: {DESTINATION}")


if __name__ == "__main__":
    prepare()
