# Installation, launch and verification

## Prerequisites and settings

Use Python 3.10 or later, Conda or an equivalent environment, Docker Desktop and the private simulator. Public source excludes governance, raw audit logs, simulator images and historical state.

Activate selamatpay and run python -m pip install -r requirements.txt from the project root. For a new installation, copy .env.example to a private .env. Supply SIM_TOKEN, MODEL_API_KEY, MODEL_NAME and a stable AUDIT_HMAC_KEY. SIM_TOKEN must match the simulator. MODEL_BASE_URL selects the model endpoint. Preserve existing private values.

## Existing demonstrated installation

Run docker compose up -d from E:\Capstone4_student. Then, from E:\scam-support-agent, run python -m evals.final_server --port 9022 --directory results/completed.

The evaluation launcher requires results/governance.db and copies it on first use, preserving stages and the kill switch. That private database is excluded from GitHub. Use the running instance if port 9022 is occupied. Each audit requires one writer.

For a fresh isolated checkout, configure its private .env and run python -m src.agent there. Its new private database starts in shadow. This creates independent state and grants no authority to modify demonstrated operational governance. Historical replay needs the original private simulator state.

## Screens

Open http://localhost:8100/setup, configure http://host.docker.internal:9022 and inspect six checks. Dashboard, Chat Tester, replay, staff, audit and policy are simulator screens. Agent endpoints require X-Sim-Token. An unauthenticated policy request returned 401 during this audit.

C01550 supplies recorded verification evidence. A new request may go directly to staff. Staff controls can alter authority or execute actions and require an authorized operator. This audit used read-only views.

## Verification

Run python -m pytest -q for the full suite. Run python -m pytest -q tests/test_financial_integration.py tests/test_approval_integration.py tests/test_security.py tests/test_audit.py for the focused selection.

Run python -m src.verify_chain results/completed/audit.jsonl only when the private audit is available. The CLI checks the chain format. The authenticated endpoint additionally checks its HMAC anchor. Tests use synthetic authority in temporary fixtures.

Practice runners consume credit and alter simulator history. Saved runs appear in [evaluation.md](evaluation.md). The hidden assessment requires separate authorization and was not invoked.

## Publication

The development workspace's Git checkout is results/publication_ready. Fetch and fast-forward it before synchronizing reviewed documents. Run python -m evals.prepare_submission from E:\scam-support-agent after synchronization.

The script normalizes text to LF, requires reviewed media, hashes final bytes and rejects unexpected files. It preserves media and Git metadata. [.gitattributes](../.gitattributes) defines matching text and binary rules.
