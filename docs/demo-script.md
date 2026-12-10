# Demo script, maximum three minutes

Recording requires the user's later authorisation. Use fictional cases only.

0:00?0:25 Open Setup and show the six endpoint checks. Identify the current stage and the latched kill switch on Dashboard.

0:25?1:05 Open a final practice case in Replay. Explain identity verification, the pending versus completed status and the staff ticket. Compare the settlement time with the staff response time. Describe an unprotected case accurately.

1:05?1:45 In a terminal run python -m pytest -q tests/test_financial_integration.py tests/test_approval_integration.py. Label these as isolated synthetic authorisation tests. Explain the RM980 emergency fixture, overdue P1 ticket, daily budget, notification and duplicate prevention. Explain that approval and execution are distinct outcomes.

1:45?2:15 Show the shadow proposal rejection test and kill switch test. These use temporary databases and fictional customers.

2:15?2:40 Open Audit for the selected live case and run python -m src.verify_chain results/completed/audit.jsonl. Explain one verification record, one policy decision and one handover.

2:40?3:00 Show evaluation.md and known-limitations.md. Distinguish demonstrated software paths from operational protection that awaits authorisation and further live verification.
