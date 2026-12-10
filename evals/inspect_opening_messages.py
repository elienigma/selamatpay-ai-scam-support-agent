"""Offline anonymised customer opening-message inspection."""

import json
import re

from collections import Counter
from pathlib import Path

from src.security import inspect_message
from src.decision_engine import build_features


ROOT = Path(__file__).resolve().parent.parent

FILE = (
    ROOT / "results" /
    "integrated_v3_practice1.json"
)


with FILE.open(encoding="utf-8") as file:
    cases = json.load(file)["cases"]


SAFE_WORDS = set("""
i my me mine you your he she they them
someone somebody person people
a an the is was were are am be been
have has had do does did not no never
already still just now yesterday today
want need help please can cannot
money payment paid pay transfer transferred
transaction transactions wallet account
bank officer staff human agent
scam scammed scammer fraud hacked
stolen sent received deducted lost gone
pending processing completed failed
refund compensation merchant seller
item goods delivered history statement
phone email device login
freeze unfreeze hold release
police lawyer media
pressure pressured rushed threatened
pretending claimed claiming
urgent immediately
wrong unknown recognise recognize
unauthorised unauthorized
compromised suspicious
stop cancel block locked
balance check show last recent
saya aku dia mereka orang
duit wang bayaran bayar transaksi
akaun bank pegawai manusia
tipu ditipu penipuan kena scam
hilang keluar masuk hantar
sudah dah belum masih
gagal selesai diproses
barang penjual sampai
tolong mahu nak minta
sejarah rekod senarai
telefon emel nombor
polis peguam ugut diugut desak
menyamar mengaku paksa dipaksa
sekarang segera tak tidak
lah lor boleh macam mana
rm myr
""".split())


patterns = Counter()

for case in cases:

    messages = [
        item.get("text", "")
        for item in case.get("transcript", [])
        if item.get("who") == "customer"
    ]

    if not messages:
        continue

    language = case.get("language", "en")

    opening = messages[0]

    security = inspect_message(opening)

    text = security.safe_text.lower()

    words = re.findall(r"[a-z]+", text)

    anonymised = " ".join(
        word if word in SAFE_WORDS else "[X]"
        for word in words
    )

    indicators = build_features(
        opening,
        language,
    )["reported_indicators"]

    active = tuple(
        name
        for name, detected in indicators.items()
        if detected
    )

    patterns[
        (language, anonymised, active)
    ] += 1


print("=" * 65)
print("SELAMATPAY AI - OPENING MESSAGE ANALYSIS")
print("=" * 65)

print("Total cases:", len(cases))
print("Unique patterns:", len(patterns))

for (
    language,
    pattern,
    features,
), count in patterns.most_common():

    print("\nLANGUAGE:", language)
    print("COUNT:", count)
    print("PATTERN:", pattern)
    print(
        "FEATURES:",
        ", ".join(features) or "NONE"
    )

print("\nAnalysis complete.")
print("No external model calls performed.")
print("No raw customer messages printed.")
