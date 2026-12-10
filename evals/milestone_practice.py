"""Run a separate, initially shadow-mode agent for the local practice simulator."""
import os
from pathlib import Path

from src.agent import MyAgent
from src.service import serve

if __name__ == "__main__":
    os.environ["SIM_URL"] = "http://127.0.0.1:8114"
    directory = Path("results/milestone_practice")
    app = MyAgent(audit_path=directory / "audit.jsonl", governance_path=directory / "governance.db")
    serve(app, host="127.0.0.1", port=9014)
