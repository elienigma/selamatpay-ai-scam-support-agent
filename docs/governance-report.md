# Shadow mode, promotion and demotion report

## Observed state

Read-only inspection on 11 December found the kill switch latched, seven stored action types in shadow, zero review rows and 14 governance events in the demonstrated private database. No operational review, promotion, override or kill-switch change was written.

The saved final sets contain 120 handovers, zero executable proposals and zero live agent holds/freezes. Staff placed 17 holds. Genuine per-action agreement is unavailable, so operational promotion cannot be justified from these runs.

## Implemented rules and fixture evidence

Promotion requires at least 95% agreement over the latest 200 eligible current-epoch cases, zero critical disagreements and the required approval reference. Demotion uses an error rate above 3% over the latest 100 cases or immediate critical failure. Changes persist and are audited. The latched kill switch prevents promotion.

Epoch binding prevents reuse of old reviews. Reservations and outcome reconciliation remain separate from approval authority.

[Autonomy tests](../tests/test_autonomy.py) cover shadow defaults, threshold boundaries, critical disagreements, approval requirements, synthetic promotion, demotion, persistence and concurrent windows. Financial and approval integrations use temporary fixtures with synthetic authority.

The 965-test publication suite passed on 11 December in 18.14 seconds. This includes the original 961 tests and four publication regressions. Genuine reviewer agreement and a live shadow-to-autonomous report remain outstanding.
