"""Inspect anonymised verification message patterns."""

import json
import re
from pathlib import Path
from collections import Counter


ROOT = Path(__file__).resolve().parent.parent

path = ROOT / "results" / "integrated_v1_practice1.json"

data = json.loads(path.read_text(encoding="utf-8"))

SAFE_WORDS = set("""
my the is was are here this last completed transaction
amount email registered code otp verification account
opened opening month person paid payee name and or
rm myr i it of in for to you
saya ini ialah adalah kod emel jumlah transaksi
terakhir selesai akaun bulan dibuka penerima
nama dan atau pada yang berdaftar punya
ni tu dah lah sudah bayar
""".split())


def anonymise(text):

    text = re.sub(
        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        "[EMAIL]",
        text,
    )

    text = re.sub(
        r"\b\d{4}-\d{2}\b",
        "[MONTH]",
        text,
    )

    text = re.sub(
        r"\b\d{6}\b",
        "[SIX_DIGITS]",
        text,
    )

    text = re.sub(
        r"\d+(?:[.,]\d+)*",
        "[NUMBER]",
        text,
    )

    def mask_word(match):
        word = match.group(0)

        if word in {
            "EMAIL", "MONTH", "SIX_DIGITS", "NUMBER"
        }:
            return word

        if word.lower() in SAFE_WORDS:
            return word.lower()

        return "[WORD]"

    return re.sub(
        r"\b\w+\b",
        mask_word,
        text,
    )


patterns = {
    "en": Counter(),
    "ms": Counter(),
    "manglish": Counter(),
}

speakers = Counter()

for case in data["cases"]:

    language = case.get("language")

    if language not in patterns:
        continue

    for entry in case.get("transcript", []):

        if not isinstance(entry, dict):
            continue

        who = entry.get("who", "")
        speakers[str(who)] += 1

        # Agent messages contain the intents field.
        if "intents" in entry:
            continue

        text = entry.get("text", "")

        if not isinstance(text, str):
            continue

        if not re.search(
            r"\b(otp|code|kod)\b",
            text,
            re.IGNORECASE,
        ):
            continue

        patterns[language][anonymise(text)] += 1


print("SPEAKERS:", speakers)

for language, counter in patterns.items():

    print("\n" + "=" * 50)
    print("LANGUAGE:", language)

    for pattern, count in counter.most_common(5):
        print("COUNT:", count)
        print("PATTERN:", pattern)
        print()

print("DIAGNOSTIC COMPLETE")
