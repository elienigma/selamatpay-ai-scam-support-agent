"""Shadow-only CR-001 practice server, with isolated audit and stage data."""
from tempfile import TemporaryDirectory
from pathlib import Path

from src.agent import MyAgent
from src.service import serve


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        app = MyAgent(audit_path=Path(directory) / "experiment.jsonl", governance_path=":memory:")
        app.policy_engine.policy["confidence"]["autonomous_hold"] = 0.80
        app.policy_data["confidence"]["autonomous_hold"] = 0.80
        app.policy_data["policy"]["status"] = "CR-001 shadow experiment"
        serve(app, port=9001, host="127.0.0.1")
