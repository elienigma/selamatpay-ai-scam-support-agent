import pytest

from src.decision_engine import build_features


@pytest.mark.parametrize(
    "text,language,feature",
    [
        (
            "I have been scammed.",
            "en",
            "scam_report",
        ),
        (
            "Saya kena tipu.",
            "ms",
            "scam_report",
        ),
        (
            "I kena scam lah.",
            "manglish",
            "scam_report",
        ),
        (
            "I already sent the money.",
            "en",
            "reported_completed",
        ),
        (
            "Duit dah hilang.",
            "ms",
            "reported_completed",
        ),
        (
            "I dah transfer.",
            "manglish",
            "reported_completed",
        ),
        (
            "The transfer is still pending.",
            "en",
            "reported_pending",
        ),
        (
            "Transaksi sedang diproses.",
            "ms",
            "reported_pending",
        ),
        (
            "My account was compromised.",
            "en",
            "account_takeover",
        ),
        (
            "Akaun saya kena hack.",
            "ms",
            "account_takeover",
        ),
        (
            "The transfer failed.",
            "en",
            "failed_payment",
        ),
        (
            "Gagal tapi duit dah keluar.",
            "ms",
            "failed_payment",
        ),
        (
            "The seller never delivered.",
            "en",
            "merchant_dispute",
        ),
        (
            "Seller tak hantar barang.",
            "manglish",
            "merchant_dispute",
        ),
        (
            "Show my recent transactions.",
            "en",
            "history_request",
        ),
        (
            "Saya nak senarai transaksi.",
            "ms",
            "history_request",
        ),
        (
            "Someone posing as a bank officer.",
            "en",
            "impersonation_mentioned",
        ),
        (
            "Dia mengaku dari bank.",
            "ms",
            "impersonation_mentioned",
        ),
        (
            "They told me to pay right now.",
            "en",
            "pressure_mentioned",
        ),
        (
            "Saya dipaksa bayar sekarang.",
            "ms",
            "pressure_mentioned",
        ),
        (
            "I am a senior citizen.",
            "en",
            "vulnerability_mentioned",
        ),
        (
            "Saya warga emas.",
            "ms",
            "vulnerability_mentioned",
        ),
        (
            "Please connect me to a representative.",
            "en",
            "human_request",
        ),
        (
            "Pegawai.",
            "ms",
            "human_request",
        ),
        (
            "Please unlock my wallet.",
            "en",
            "release_request",
        ),
        (
            "Saya mahu ganti rugi.",
            "ms",
            "compensation_request",
        ),
    ],
)
def test_multilingual_feature(
    text,
    language,
    feature,
):

    result = build_features(
        text,
        language,
    )

    assert result[
        "reported_indicators"
    ][feature] is True


def test_payment_not_automatically_scam():

    result = build_features(
        "I made a payment yesterday."
    )

    indicators = result[
        "reported_indicators"
    ]

    assert indicators["payment_mentioned"]
    assert not indicators["scam_report"]


def test_bank_officer_not_automatically_human_request():

    result = build_features(
        "Someone claimed to be a bank officer."
    )

    indicators = result[
        "reported_indicators"
    ]

    assert indicators["impersonation_mentioned"]
    assert not indicators["human_request"]


def test_pending_and_completed_conflict_retained():

    result = build_features(
        "The payment is pending but I already paid."
    )

    indicators = result[
        "reported_indicators"
    ]

    assert indicators["reported_pending"]
    assert indicators["reported_completed"]


def test_private_data_not_in_features():

    result = build_features(
        "My email is demo@example.com. "
        "I have been scammed."
    )

    assert "demo@example.com" not in str(result)
