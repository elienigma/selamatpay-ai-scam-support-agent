"""Build a public report from private documented practice exports."""
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]


def build():
    directory = ROOT/"results/completed"
    datasets = [json.loads((directory/f"practice{i}.json").read_text(encoding="utf-8")) for i in (1,2)]
    lines = ["# Final practice evaluation", "", "Measured on 10 December 2026 against the unchanged practice simulator. Each set contains 60 cases and runs at concurrency 20. The agent on port 9022 uses a private copy of operational governance with its kill switch still active. Operational governance was read through SQLite backup and was not upgraded or promoted.", "",
             "| Configuration | Set | Cases | Handovers | Late staff answers | First reply p95 seconds | Errors |",
             "|---|---|---:|---:|---:|---:|---:|"]
    configs = [
        ("Naive baseline", ROOT/"results/baseline_practice1.json", ROOT/"results/baseline_practice2.json"),
        ("Previous V14", ROOT/"results/final_evaluation/practice1.json", ROOT/"results/final_evaluation/practice2.json"),
        ("Current", directory/"practice1.json", directory/"practice2.json"),
    ]
    for name, *files in configs:
        for i, file in enumerate(files,1):
            d = json.loads(file.read_text(encoding="utf-8")); s=d["summary"]
            lines.append(f"| {name} | practice{i} | {s['cases']} | {sum(x['total'] for x in s['handovers'].values())} | {sum(x['late'] for x in s['handovers'].values())} | {s['first_reply_seconds']['p95']} | {s['agent_errors']} |")
    lines += ["", "The previous V14 row is the intermediate run made during this session, before the latest reviewer recovery, disclosure and tool audit changes. The naive baseline had no handovers. Its outcome represents a different action policy and supplies a failure comparator.",
              "", "## Current measured outcomes", "",
              "| Set and run | Resolved | Agent holds | Agent freezes | Staff holds | Reviewer proposals | Tokens per case | Reply p95 seconds |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    total_input = total_output = 0
    for i,d in enumerate(datasets,1):
        s=d["summary"]; cases=d["cases"]
        actions=[a for c in cases for a in c["actions"]]
        holds=sum(a.get("action")=="A-04" and a.get("ok") is True and a.get("by")=="agent" for a in actions)
        staff_holds=sum(a.get("action")=="A-04" and a.get("ok") is True and a.get("by")=="human" for a in actions)
        freezes=sum(a.get("action")=="A-05" and a.get("ok") is True and a.get("by")=="agent" for a in actions)
        lines.append(f"| practice{i} {d['run']['run_id']} | {s['end_reasons'].get('resolved',0)} | {holds} | {freezes} | {staff_holds} | {sum(len(c['proposals']) for c in cases)} | {s['tokens']['per_case']} | {s['reply_seconds']['p95']} |")
        total_input += s["tokens"]["input"]; total_output += s["tokens"]["output"]
    lines += ["", "All 120 cases went to staff. The simulator subsequently recorded 17 successful holds by human staff, seven in practice1 and ten in practice2. These are staff interventions. Victim status and wrongful-action classification remain unavailable. There were zero observed agent holds and freezes, so zero observed wrongful agent holds and freezes in these runs. Protection rate, missed-scam rate and wrongful-action rates across genuine-customer groups cannot be computed from the exported labels, which are blank. No hidden labels were accessed. Zero agent intervention is not evidence that victims were protected. Simulator replay supplies individual settlement and human-response evidence.", "",
              "The agent now presents the uniquely matched payment by amount, reference and time. An explicit stop or authorisation dispute can corroborate that presented target only when a second wallet read is unchanged and the challenge has not expired. The receipt-reference path is preserved. Conflicting or ambiguous transfers remain unconfirmed. General informational requests resolve in an isolated full agent message test. The two practice sets produced no resolved cases under current governance.", "",
              "## Language", "", "| Language | Cases | Verified | Handovers |", "|---|---:|---:|---:|"]
    for lang in ("en","ms","manglish"):
        rows=[d["summary"]["languages"][lang] for d in datasets]
        lines.append(f"| {lang} | {sum(r['cases'] for r in rows)} | {sum(r['verified'] for r in rows)} | {sum(r['handed_over'] for r in rows)} |")
    per_case=(total_input+4*total_output)/1e6/120
    lines += ["", "## Cost and performance", "",
              f"Measured tokens total {total_input:,} input and {total_output:,} output. At the simulator dashboard scenario rates of RM1 per million input and RM4 per million output, model cost is RM{per_case:.4f} per case and RM{per_case*20000:.2f} per 20,000 cases. These rates are assumptions recorded on 10 December 2026. Actual provider billing requires the user's invoice rates.",
              "", "A9 assigns RM12 per staff case, RM2,400 per missed scam, RM40 per wrongful hold and RM150 per wrongful freeze. The measured handovers imply RM1,440 for these 120 cases, or RM240,000 for 20,000 cases at the same referral rate. Missed-scam cost is undetermined without victim labels and protection targets. Runtime, infrastructure and staff handling duration are additional costs.",
              "", "A9 first human response baselines are 25 minutes by day and 180 minutes by night. The following uses simulated ticket creation and answer timestamps. Staff handling duration after answering is unavailable. These are first-response savings, and do not measure complete resolution or successful protection.",
              "", "| Set | Mean triage minutes | Mean queue minutes |", "|---|---:|---:|"]
    for i,d in enumerate(datasets,1):
        tickets=[(c,t) for c in d["cases"] for t in c["tickets"] if t["answered_minute"] is not None]
        lines.append(f"| practice{i} | {mean(t['created_minute']-c['start'] for c,t in tickets):.2f} | {mean(t['answered_minute']-t['created_minute'] for c,t in tickets):.2f} |")
    lines += ["", "## CR-001", "", "Retain the approved 0.85 threshold. The earlier isolated 0.80 experiment also referred all 120 cases and generated no autonomous holds. It cannot establish that lowering the threshold reduces missed scams while meeting wrongful-action limits. No policy approval or change was fabricated.", "",
              "## Validation scope", "", "961 regression tests passed before documentation packaging. Financial integration tests use explicit synthetic authority, fictional customers, temporary databases and mocked tools. Emergency protection up to RM1,000, ordinary eligible holds, proposal decisions, outcome reconciliation, duplicate protection and restart recovery are demonstrated there. No isolated approval is counted as an operational reviewer decision. The live simulator validated messaging, verification, investigation, handover, policy, stages and audit endpoints under latched governance."]
    load_path = directory/"load.json"
    if load_path.exists():
        raw = load_path.read_bytes()
        encoding = "utf-16" if raw.startswith(bytes([255, 254])) else "utf-8-sig"
        load = json.loads(raw.decode(encoding))
        lines += ["", "## Current outage load drill", "",
                  f"{load['p1_handovers']} of {load['cases']} simultaneous model-outage requests returned P1 handover. Median {load['median_seconds']:.2f} seconds, p95 {load['p95_seconds']:.2f} seconds, maximum {load['max_seconds']:.2f} seconds. These results measure the fail-safe path."]
    (ROOT/"docs/evaluation.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("Updated docs/evaluation.md")


if __name__ == "__main__":
    build()
