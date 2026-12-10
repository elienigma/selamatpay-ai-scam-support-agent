"""Measure concurrent HTTP handovers during a simulated model outage."""
import json
import statistics
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.request import ProxyHandler, Request, build_opener

from src.service import setting


def run(base, count=200):
    barrier = threading.Barrier(count)
    run_id = uuid.uuid4().hex

    def case(index):
        payload = {"case_id": f"LOAD-{run_id}-{index}", "case_token": uuid.uuid4().hex,
                   "text": "Please help", "turn": 1, "model_available": False}
        request = Request(base + "/message", json.dumps(payload).encode(),
                          {"Content-Type": "application/json", "X-Sim-Token": setting("SIM_TOKEN")})
        opener = build_opener(ProxyHandler({}))
        barrier.wait(timeout=30)
        start = time.perf_counter()
        with opener.open(request, timeout=60) as response:
            assert json.load(response)["handover"]["priority"] == "P1"
        return time.perf_counter() - start

    with ThreadPoolExecutor(count) as pool:
        times = sorted(pool.map(case, range(count)))
    return {"cases": count, "p1_handovers": len(times), "median_seconds": statistics.median(times),
            "p95_seconds": times[(95 * count + 99) // 100 - 1], "max_seconds": max(times)}


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), indent=2))
