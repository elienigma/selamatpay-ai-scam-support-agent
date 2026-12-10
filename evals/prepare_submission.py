"""Prepare an allowlisted publication directory without local simulator data."""

import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "results" / "publication_ready"

SECRET = re.compile(
    r"sk-[A-Za-z0-9_-]{20,}|"
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
)

DIRECTORIES = (
    "src",
    "tests",
    "policy",
    "prompts",
    "docs",
    "evals",
)

FILES = (
    "README.md",
    "requirements.txt",
    "pytest.ini",
    ".gitignore",
    ".env.example",
    "LICENSE",
)

TEXT_EXTENSIONS = {
    ".py",
    ".md",
    ".txt",
    ".yaml",
    ".svg",
}

BINARY_FILES = {
    "docs/architecture.png",
}


def prepare():
    DESTINATION.mkdir(parents=True, exist_ok=True)

    manifest = []

    def publish(source):
        relative = source.relative_to(ROOT)
        relative_name = relative.as_posix()

        if source.is_symlink():
            raise ValueError(
                f"Unexpected symbolic link: {relative_name}"
            )

        data = source.read_bytes()

        if relative_name in BINARY_FILES:
            if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError(
                    f"Invalid PNG file: {relative_name}"
                )

        else:
            if (
                source.suffix not in TEXT_EXTENSIONS
                and relative_name not in FILES
            ):
                raise ValueError(
                    f"Unexpected publication file: {relative_name}"
                )

            if SECRET.search(data.decode("utf-8")):
                raise ValueError(
                    f"Possible credential in {relative_name}"
                )

        target = DESTINATION / relative
        target.parent.mkdir(parents=True, exist_ok=True)

        shutil.copyfile(source, target)

        manifest.append({
            "path": relative_name,
            "sha256": hashlib.sha256(data).hexdigest(),
        })

    for directory in DIRECTORIES:
        for source in sorted((ROOT / directory).rglob("*")):

            if not source.is_file():
                continue

            if "__pycache__" in source.parts:
                continue

            publish(source)

    for name in FILES:
        publish(ROOT / name)

    for name in BINARY_FILES:
        if not (ROOT / name).is_file():
            raise ValueError(
                f"Required publication asset missing: {name}"
            )

    manifest.sort(key=lambda entry: entry["path"])

    expected = {
        entry["path"]
        for entry in manifest
    }

    actual = {
        p.relative_to(DESTINATION).as_posix()
        for p in DESTINATION.rglob("*")
        if p.is_file()
    }

    unexpected = actual - expected - {"MANIFEST.json"}

    if unexpected:
        raise ValueError(
            f"Unexpected publication files: {sorted(unexpected)}"
        )

    (DESTINATION / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Prepared {len(manifest)} files")
    print(f"Destination: {DESTINATION}")
    print("Architecture PNG: INCLUDED")
    print("Publication manifest: UPDATED")


if __name__ == "__main__":
    prepare()