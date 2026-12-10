from unittest.mock import Mock

import pytest

from src.autonomy import AutonomyController
from src.service_routing import (
    resolve_service_stage,
)


@pytest.mark.parametrize(
    "action",
    ["A-01", "A-02"],
)
def test_read_only_actions(action):

    autonomy = AutonomyController(":memory:")

    assert resolve_service_stage(
        action,
        autonomy,
    ) == "autonomous"


@pytest.mark.parametrize(
    "action",
    [
        "A-03",
        "A-04",
        "A-05",
        "A-06",
        "A-07",
        "A-08",
    ],
)
def test_governed_actions_start_shadow(action):

    autonomy = AutonomyController(":memory:")

    assert resolve_service_stage(
        action,
        autonomy,
    ) == "shadow"


@pytest.mark.parametrize(
    "action",
    [
        "A-09",
        "A-10",
        "A-11",
        "UNKNOWN",
        "",
    ],
)
def test_restricted_actions(action):

    autonomy = AutonomyController(":memory:")

    assert resolve_service_stage(
        action,
        autonomy,
    ) == "shadow"


@pytest.mark.parametrize(
    "stage",
    [
        "shadow",
        "approval",
        "autonomous",
    ],
)
def test_valid_governed_stage(stage):

    autonomy = Mock()

    autonomy.kill_switch_active = False

    autonomy.get_stage.return_value = stage

    assert resolve_service_stage(
        "A-04",
        autonomy,
    ) == stage


@pytest.mark.parametrize(
    "stage",
    [
        None,
        "",
        "invalid",
        "unrestricted",
    ],
)
def test_invalid_stage_fails_closed(stage):

    autonomy = Mock()

    autonomy.kill_switch_active = False

    autonomy.get_stage.return_value = stage

    assert resolve_service_stage(
        "A-04",
        autonomy,
    ) == "shadow"


@pytest.mark.parametrize(
    "action",
    [
        "A-03",
        "A-04",
        "A-05",
        "A-06",
        "A-07",
        "A-08",
    ],
)
def test_kill_switch(action):

    autonomy = Mock()

    autonomy.kill_switch_active = True

    autonomy.get_stage.return_value = (
        "autonomous"
    )

    assert resolve_service_stage(
        action,
        autonomy,
    ) == "shadow"


@pytest.mark.parametrize(
    "action",
    ["A-01", "A-02"],
)
def test_read_only_during_kill_switch(action):

    autonomy = AutonomyController(":memory:")

    autonomy.kill_switch()

    assert resolve_service_stage(
        action,
        autonomy,
    ) == "autonomous"


def test_controller_not_modified():

    autonomy = AutonomyController(":memory:")

    before = autonomy.snapshot()

    resolve_service_stage(
        "A-02",
        autonomy,
    )

    assert autonomy.snapshot() == before