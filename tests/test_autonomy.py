import pytest

from src.autonomy import AutonomyController


@pytest.fixture
def controller():

    app = AutonomyController(":memory:")

    yield app

    app.close()


def add_reviews(
    controller,
    action="A-04",
    count=200,
    disagreements=0,
    critical=False,
):

    for index in range(count):

        controller.record_review(
            action=action,
            case_id=f"TEST-{index}",
            agreed=index >= disagreements,
            critical=critical and index == 0,
        )


def promote(controller, action="A-04"):

    return controller.promote(
        action,
        cco_approved=True,
        approval_reference="UNIT-TEST-APPROVAL",
    )


def test_initial_shadow(controller):

    for record in controller.snapshot().values():

        assert record["stage"] == "shadow"

        assert record["cases"] == 0


def test_unknown_action_shadow(controller):

    assert (
        controller.get_stage("A-99")
        == "shadow"
    )


def test_insufficient_reviews(controller):

    add_reviews(controller, count=199)

    result = controller.promotion_eligibility(
        "A-04"
    )

    assert not result["eligible"]

    assert (
        result["reason"]
        == "INSUFFICIENT_REVIEWS"
    )


def test_exact_agreement_threshold(controller):

    add_reviews(
        controller,
        disagreements=10,
    )

    result = controller.promotion_eligibility(
        "A-04"
    )

    assert result["eligible"]

    assert result["agreement"] == 0.95


def test_below_agreement_threshold(controller):

    add_reviews(
        controller,
        disagreements=11,
    )

    result = controller.promotion_eligibility(
        "A-04"
    )

    assert not result["eligible"]


def test_critical_disagreement_blocks_promotion(
    controller,
):

    add_reviews(
        controller,
        disagreements=1,
        critical=True,
    )

    result = controller.promotion_eligibility(
        "A-04"
    )

    assert not result["eligible"]

    assert (
        result["reason"]
        == "CRITICAL_DISAGREEMENTS"
    )


def test_no_automatic_promotion(controller):

    add_reviews(controller)

    assert (
        controller.get_stage("A-04")
        == "shadow"
    )


def test_cco_approval_required(controller):

    add_reviews(controller)

    result = controller.promote("A-04")

    assert not result["promoted"]

    assert (
        result["reason"]
        == "CCO_APPROVAL_REQUIRED"
    )


def test_approval_reference_required(controller):

    add_reviews(controller)

    result = controller.promote(
        "A-04",
        cco_approved=True,
    )

    assert not result["promoted"]


def test_shadow_to_approval(controller):

    add_reviews(controller)

    result = promote(controller)

    assert result["promoted"]

    assert (
        controller.get_stage("A-04")
        == "approval"
    )


def test_duplicate_review(controller):

    controller.record_review(
        "A-04", "CASE-1", True
    )

    result = controller.record_review(
        "A-04", "CASE-1", True
    )

    assert not result["recorded"]

    assert (
        controller.snapshot()["A-04"]["cases"]
        == 1
    )


def test_conflicting_duplicate(controller):

    controller.record_review(
        "A-04", "CASE-1", True
    )

    with pytest.raises(ValueError):

        controller.record_review(
            "A-04", "CASE-1", False
        )


def test_invalid_critical_agreement(controller):

    with pytest.raises(ValueError):

        controller.record_review(
            "A-04",
            "CASE-1",
            True,
            critical=True,
        )


def test_invalid_action(controller):

    with pytest.raises(ValueError):

        controller.record_review(
            "A-99", "CASE-1", True
        )


def test_critical_demotion(controller):

    add_reviews(controller)

    promote(controller)

    controller.record_review(
        "A-04",
        "CRITICAL-CASE",
        False,
        critical=True,
    )

    assert (
        controller.get_stage("A-04")
        == "shadow"
    )


def test_three_percent_does_not_demote(
    controller,
):

    add_reviews(controller)

    promote(controller)

    for index in range(3):

        controller.record_review(
            "A-04",
            f"DISAGREE-{index}",
            False,
        )

    assert (
        controller.get_stage("A-04")
        == "approval"
    )


def test_above_three_percent_demotes(controller):

    add_reviews(controller)

    promote(controller)

    for index in range(96):
        controller.record_review("A-04", f"APPROVAL-AGREE-{index}", True)

    for index in range(4):

        controller.record_review(
            "A-04",
            f"DISAGREE-{index}",
            False,
        )

    assert (
        controller.get_stage("A-04")
        == "shadow"
    )


@pytest.mark.parametrize(
    "action",
    ["A-06", "A-08"],
)
def test_human_only_actions(controller, action):

    add_reviews(controller, action=action)

    result = controller.promotion_eligibility(
        action
    )

    assert not result["eligible"]


@pytest.mark.parametrize(
    "action",
    ["A-05", "A-07"],
)
def test_approval_only_actions(controller, action):

    add_reviews(controller, action=action)

    promote(controller, action)

    result = controller.promotion_eligibility(
        action
    )

    assert not result["eligible"]

    assert (
        result["reason"]
        == "MAXIMUM_STAGE_REACHED"
    )


def test_kill_switch_dry_run(controller):

    add_reviews(controller)

    promote(controller)

    result = controller.kill_switch(
        dry_run=True
    )

    assert result["ok"]

    assert not controller.kill_switch_active

    assert (
        controller.get_stage("A-04")
        == "approval"
    )


def test_kill_switch_activation(controller):

    add_reviews(controller)

    promote(controller)

    controller.kill_switch()

    assert controller.kill_switch_active

    for record in controller.snapshot().values():

        assert record["stage"] == "shadow"


def test_kill_switch_blocks_promotion(controller):

    add_reviews(controller)

    controller.kill_switch()

    result = controller.promotion_eligibility(
        "A-04"
    )

    assert not result["eligible"]

    assert (
        result["reason"]
        == "KILL_SWITCH_ACTIVE"
    )


def test_persistent_reviews(tmp_path):

    path = tmp_path / "governance.db"

    first = AutonomyController(path)

    add_reviews(first)

    first.close()

    second = AutonomyController(path)

    assert (
        second.snapshot()["A-04"]["cases"]
        == 200
    )

    second.close()


def test_persistent_stage(tmp_path):

    path = tmp_path / "governance.db"

    first = AutonomyController(path)

    add_reviews(first)

    promote(first)

    first.close()

    second = AutonomyController(path)

    assert (
        second.get_stage("A-04")
        == "approval"
    )

    second.close()


def test_persistent_kill_switch(tmp_path):

    path = tmp_path / "governance.db"

    first = AutonomyController(path)

    first.kill_switch()

    first.close()

    second = AutonomyController(path)

    assert second.kill_switch_active

    second.close()

def test_stage_reviews_not_reused(controller):
    add_reviews(controller)
    assert promote(controller)["promoted"]
    assert controller.promotion_eligibility("A-04")["reason"] == "INSUFFICIENT_REVIEWS"
    for index in range(200):
        controller.record_review("A-04", f"APPROVAL-{index}", True)
    assert promote(controller)["stage"] == "autonomous"

def test_authorised_fixture_override(controller):
    with pytest.raises(ValueError):
        controller.override_stage("A-04", "autonomous", "customer", "fixture")
    assert controller.override_stage("A-04", "approval", "Chief Compliance Officer", "test-only")["stage"] == "approval"
    assert controller.snapshot()["A-04"]["cases"] == 0
    controller.kill_switch()
    with pytest.raises(ValueError):
        controller.override_stage("A-04", "autonomous", "Chief Compliance Officer", "test-only")

def test_concurrent_promotions_use_one_epoch(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    path = tmp_path/"concurrent.db"
    initial = AutonomyController(path)
    add_reviews(initial)
    initial.close()

    def promote_once(_):
        instance = AutonomyController(path)
        try:
            return instance.promote("A-04", True, "synthetic-test-approval")
        finally:
            instance.close()

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(promote_once, range(2)))
    assert sum(row.get("promoted") is True for row in results) == 1
    instance = AutonomyController(path)
    assert instance.get_stage("A-04") == "approval"
    assert not instance.promotion_eligibility("A-04")["eligible"]
    instance.close()
