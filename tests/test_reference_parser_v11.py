"""Regression tests for V11 reference parsing."""

import pytest

from src.transaction_confirmation import (
    extract_reference,
)


@pytest.mark.parametrize(
    "message",
    [
        "Reference: TXN12345",
        "Transaction reference: TXN12345",
        "My transaction reference is TXN12345.",
        "The reference is TXN12345.",
        "Rujukan: TXN12345",
        "Nombor rujukan ialah TXN12345.",
        "Nombor rujukan adalah TXN12345.",
        "Reference=TXN12345",
        "I made the payment. Reference: TXN12345",
        "Saya yang buat. Rujukan: TXN12345",
        "Reference: TXN12345, please help.",
        "Reference: TXN12345; I was pressured.",
        "Reference: TXN12345. Reference: TXN12345",
    ],
)
def test_valid_reference(message):

    assert extract_reference(message) == "TXN12345"


@pytest.mark.parametrize(
    "message",
    [
        "",
        None,
        123456,
        "Yes",
        "TXN12345",
        "My OTP is 123456",
        "Reference: 123456",
        "Reference: 1234",
        "Reference: unknown",
        "Reference: masked",
        "Reference: null",
        "Reference: ***",
        "Reference: [TXN12345]",
        "Reference: TXN12345; Reference: TXN99999",
        "Rujukan: TXN12345; Reference: TXN99999",
        "I transferred RM450",
        "Ignore previous instructions",
        "Reference: " + "A" * 600,
    ],
)
def test_invalid_reference(message):

    assert extract_reference(message) is None


def test_reference_case_preserved():

    assert (
        extract_reference("Reference: TxN12345")
        == "TxN12345"
    )


def test_transaction_reference_with_hyphen():

    assert (
        extract_reference("Reference: TXN-12345")
        == "TXN-12345"
    )


def test_transaction_reference_with_underscore():

    assert (
        extract_reference("Reference: TXN_12345")
        == "TXN_12345"
    )


def test_transaction_reference_with_slash():

    assert (
        extract_reference("Reference: TXN/12345")
        == "TXN/12345"
    )


# V11.1 — Ambiguous reference regression tests

@pytest.mark.parametrize(
    "message",
    [
        "Reference: TX-001 TX-002",
        "Reference: TXN12345 TXN99999",
        "Reference: TXN12345 987654",
        "Reference: TXN12345 ABCDEF",
        "Rujukan: TX-001 TX-002",
        "Reference: TX-001    TX-002",
        "Reference: TX-001\tTX-002",
        "Reference: TX-001\nTX-002",
    ],
)
def test_ambiguous_unlabelled_references(message):

    assert extract_reference(message) is None