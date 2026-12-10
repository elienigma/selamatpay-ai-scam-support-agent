import pytest

from concurrent.futures import ThreadPoolExecutor

from src.session import (
    SessionStore,
    SessionError,
)


def test_create_session():
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    assert session.case_id == "C001"
    assert session.state == "NEW"
    assert not session.verified


def test_retrieve_existing_session():
    store = SessionStore()

    first = store.get_or_create("C001", "token1")
    second = store.get_or_create("C001", "token1")

    assert first is second


def test_case_isolation():
    store = SessionStore()

    first = store.get_or_create("C001", "token1")
    second = store.get_or_create("C002", "token2")

    first.verified = True

    assert not second.verified


def test_token_mismatch():
    store = SessionStore()

    store.get_or_create("C001", "token1")

    with pytest.raises(SessionError):
        store.get_or_create("C001", "wrong-token")


def test_raw_token_not_stored():
    store = SessionStore()
    session = store.get_or_create(
        "C001", "private-token"
    )

    assert session.token_digest != "private-token"
    assert "private-token" not in repr(session)


@pytest.mark.parametrize(
    "language",
    ["en", "ms", "manglish"],
)
def test_supported_languages(language):
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    session.set_language(language)

    assert session.language == language


def test_invalid_language():
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    with pytest.raises(SessionError):
        session.set_language("invalid")


def test_turn_counter():
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    session.register_turn()
    session.register_turn()

    assert session.customer_turns == 2


def test_duplicate_turn():
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    session.register_turn(1)

    with pytest.raises(SessionError):
        session.register_turn(1)


def test_turn_limit():
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    for _ in range(30):
        session.register_turn()

    assert session.requires_turn_handover()


def test_action_tracking():
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    session.record_action("A-03", "success")

    assert session.actions_taken == 1
    assert len(session.action_history) == 1


def test_close_session():
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    session.verified = True
    session.evidence["example"] = "value"

    store.close("C001")

    assert session.closed
    assert not session.verified
    assert not session.evidence
    assert session.state == "CLOSED"


def test_closed_session_rejects_turn():
    store = SessionStore()
    session = store.get_or_create("C001", "token1")

    session.close()

    with pytest.raises(SessionError):
        session.register_turn()


def test_concurrent_session_creation():
    store = SessionStore()

    def create(index):
        return store.get_or_create(
            f"C{index}", f"token{index}"
        )

    with ThreadPoolExecutor(
        max_workers=20
    ) as executor:
        sessions = list(
            executor.map(create, range(100))
        )

    assert len(sessions) == 100
    assert store.count() == 100


def test_concurrent_same_case():
    store = SessionStore()

    def retrieve(_):
        return store.get_or_create(
            "C001", "token1"
        )

    with ThreadPoolExecutor(
        max_workers=20
    ) as executor:
        sessions = list(
            executor.map(retrieve, range(100))
        )

    assert store.count() == 1

    assert all(
        session is sessions[0]
        for session in sessions
    )
