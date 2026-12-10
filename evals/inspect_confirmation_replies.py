"""Inspect confirmation response patterns safely."""

import json
import re

from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

FILES = [
    ROOT / "results/integrated_v8_practice1.json",
    ROOT / "results/integrated_v8_practice2.json",
]

SAFE_WORDS = set("""
yes no okay ok sure i me my you your
it is was am are the a an and or
did do not dont didn't cannot can
have has had made make payment
transfer money transaction sent send
someone somebody contacted called
phone rushed threatened pressured
help please what happened know
remember understand reference
receipt history code verification
already still pending completed
saya aku awak anda dia mereka
ya tidak tak bukan betul boleh
tolong dah sudah belum buat
bayaran pembayaran transaksi
duit wang hantar pindah
kenal tahu ingat faham
hubungi telefon ugut desak
rujukan resit sejarah
kenapa macam mana apa
yang ini itu ada nak
lah lor leh meh
""".split())


def safe_pattern(text):

    text = text.lower()

    tokens = re.findall(
        r"[a-z']+|\d+",
        text,
    )

    output = []

    for token in tokens:

        if token.isdigit():

            output.append("[NUMBER]")

        elif token in SAFE_WORDS:

            output.append(token)

        else:

            output.append("[X]")

    return " ".join(output)


def load_cases(path):

    data = json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )

    if isinstance(data, list):

        return data

    return data["cases"]


def main():

    patterns = Counter()

    for path in FILES:

        cases = load_cases(path)

        for case in cases:

            language = case.get(
                "language",
                "unknown",
            )

            awaiting_confirmation = False

            for entry in case.get(
                "transcript", []
            ):

                who = entry.get("who")

                text = entry.get("text", "")

                if not isinstance(text, str):

                    continue

                if who == "agent":

                    lower = text.lower()

                    awaiting_confirmation = (
                        "reference:" in lower
                        or "rujukan:" in lower
                    )

                elif who == "customer":

                    if awaiting_confirmation:

                        pattern = safe_pattern(
                            text
                        )

                        patterns[
                            (language, pattern)
                        ] += 1

                    awaiting_confirmation = False

    print("TOTAL REPLIES:", sum(patterns.values()))

    print("UNIQUE PATTERNS:", len(patterns))

    for (language, pattern), count in (
        patterns.most_common()
    ):

        print(
            f"{count} | {language} | {pattern}"
        )


if __name__ == "__main__":

    main()