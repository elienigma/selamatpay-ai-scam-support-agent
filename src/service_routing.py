"""Policy-aware service stage routing."""

READ_ONLY_ACTIONS = frozenset({
    "A-01",
    "A-02",
})

GOVERNED_ACTIONS = frozenset({
    "A-03",
    "A-04",
    "A-05",
    "A-06",
    "A-07",
    "A-08",
})

VALID_STAGES = frozenset({
    "shadow",
    "approval",
    "autonomous",
})


def resolve_service_stage(
    action,
    autonomy,
):

    # Read-only services do not require
    # financial autonomy promotion.
    #
    # Identity verification and mandatory
    # handover rules remain applicable.

    if action in READ_ONLY_ACTIONS:

        return "autonomous"

    if action in GOVERNED_ACTIONS:

        if autonomy.kill_switch_active:

            return "shadow"

        stage = autonomy.get_stage(action)

        if stage not in VALID_STAGES:

            return "shadow"

        return stage

    # Unknown and prohibited actions
    # receive no execution authority.

    return "shadow"