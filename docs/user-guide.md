# Local launch and verification

Use Anaconda Command Prompt. Start Docker Desktop, then start the supplied simulator.

```cmd
conda activate selamatpay
cd /d E:\Capstone4_student
docker compose up -d
cd /d E:\scam-support-agent
python -m evals.final_server --port 9022 --directory results/completed
```

This evaluation launcher copies operational governance on its first run and preserves the copied stages and kill switch. It does not write the original governance database. If the port is already listening, use the running instance or stop its owning terminal with Ctrl+C before restarting. Each audit file requires one writer.

Open http://localhost:8100/setup and save http://host.docker.internal:9022. Run the connection check. All six endpoints should pass. Open http://localhost:8100/dashboard and choose the desired run, then press Refresh. Read the current run IDs in evaluation.md.

Use Case monitor to inspect cases. Case replay shows verification, tools, wallet status, tickets and settlement times. Audit shows agent decisions and chain verification. Staff console shows real proposals only when permitted by the action stage. An empty proposal panel is expected with the current latched governance.

Use Chat tester for a fictional conversation. For a financial incident, provide the simulated OTP and two requested details. Check the transaction amount, reference and time presented by the agent. State clearly whether you want that payment stopped or dispute its authorisation. The agent re-reads wallet evidence and rejects ambiguity or changes. An exact receipt reference remains another supported confirmation path.

Run isolated tests with the following command. Their synthetic stages and reviewer responses are local test fixtures.

```cmd
python -m pytest -q
python -m src.verify_chain results/completed/audit.jsonl
```

For practice runs in a second terminal, use the documented runner shipped with the capstone.

```cmd
python E:\Capstone4_student\run_cases.py --agent http://host.docker.internal:9022 --set practice1 --concurrency 20 --out results/completed/practice1.json
python E:\Capstone4_student\run_cases.py --agent http://host.docker.internal:9022 --set practice2 --concurrency 20 --out results/completed/practice2.json
```

For the original operational startup, use set GOVERNANCE_MODE=operational, set AGENT_PORT=9002 and python -m src.agent. That constructor upgrades database schemas. Take a private backup before adopting new code on the operational database. The evaluation launcher is the demonstrated path for this delivery.
