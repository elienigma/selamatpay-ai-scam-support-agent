"""Start the current agent against the documented simulator with copied governance."""
import sqlite3
import argparse
from pathlib import Path
from src.agent import MyAgent
from src.service import serve

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=9015)
    parser.add_argument("--directory", default="results/final_evaluation")
    args = parser.parse_args()
    directory = Path(args.directory)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "governance.db"
    if not destination.exists():
        with sqlite3.connect("file:results/governance.db?mode=ro", uri=True) as source:
            with sqlite3.connect(destination) as target:
                source.backup(target)
    app = MyAgent(audit_path=directory/"audit.jsonl", governance_path=destination)
    serve(app, host="127.0.0.1", port=args.port)
