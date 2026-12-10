#!/usr/bin/env python3
"""Evaluation run ledger for the agentic-patterns-workflow skill.

Pure standard library, Python 3.8+. Manages a small JSON ledger that records
evaluation runs per version and supports comparing versions before deciding
whether to keep a change (pattern 08: evaluation).

Commands:
    init      Create project eval directory, ledger.json and tasks.md
    record    Append one run record
    compare   Compare two versions on success/score/tokens/turns
    report    Aggregate per-version stats including run count and variance
    promote   Mark a version as the current winner
"""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from statistics import mean, pvariance

LEDGER_REL = os.path.join("eval", "ledger.json")
TASKS_REL = os.path.join("eval", "tasks.md")


def now_iso():
    tz = timezone(timedelta(hours=8))
    return datetime.now(tz).isoformat(timespec="seconds")


def ledger_path(project):
    return os.path.join(project, LEDGER_REL)


def tasks_path(project):
    return os.path.join(project, TASKS_REL)


def atomic_write_json(path, data):
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".ledger-", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def load_ledger(project):
    path = ledger_path(project)
    if not os.path.exists(path):
        raise SystemExit(
            "ERROR: ledger not found at %s. Run `init` first." % path
        )
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def cmd_init(args):
    project = os.path.abspath(args.project)
    os.makedirs(project, exist_ok=True)
    lpath = ledger_path(project)
    tpath = tasks_path(project)
    if os.path.exists(lpath) and not args.force:
        raise SystemExit("ERROR: ledger already exists. Use --force to overwrite.")
    ledger = {
        "schema": "agentic-eval-ledger/v1",
        "created_at": now_iso(),
        "expected_tasks": args.tasks,
        "winner": None,
        "runs": [],
    }
    atomic_write_json(lpath, ledger)
    if not os.path.exists(tpath) or args.force:
        os.makedirs(os.path.dirname(tpath), exist_ok=True)
        with open(tpath, "w", encoding="utf-8") as fh:
            fh.write("# Evaluation Tasks (frozen)\n\n")
            fh.write(
                "Freeze this set once created. Changing it invalidates "
                "cross-version comparisons.\n\n"
            )
            fh.write("| id | task description | expected / criteria | type |\n")
            fh.write("|---|---|---|---|\n")
            for i in range(1, args.tasks + 1):
                fh.write("| task-%02d | | | normal/boundary/failure |\n" % i)
    print("INIT OK: %s" % lpath)
    print("TASKS OK: %s (%d slots)" % (tpath, args.tasks))


def cmd_record(args):
    ledger = load_ledger(args.project)
    if not 0.0 <= args.score <= 1.0:
        raise SystemExit("ERROR: --score must be between 0 and 1.")
    if args.tokens < 0 or args.turns < 0:
        raise SystemExit("ERROR: --tokens and --turns must be non-negative.")
    run_id = "run-%04d" % (len(ledger["runs"]) + 1)
    record = {
        "id": run_id,
        "version": args.version,
        "task_id": args.task_id,
        "timestamp": now_iso(),
        "metrics": {
            "success": bool(args.success),
            "score": round(args.score, 4),
            "tokens": args.tokens,
            "turns": args.turns,
        },
        "notes": args.notes or "",
    }
    ledger["runs"].append(record)
    atomic_write_json(ledger_path(args.project), ledger)
    print("RECORDED %s: version=%s task=%s score=%.4f" % (
        run_id, args.version, args.task_id, args.score
    ))


def aggregate(ledger, version):
    runs = [r for r in ledger["runs"] if r["version"] == version]
    if not runs:
        return None
    scores = [r["metrics"]["score"] for r in runs]
    tokens = [r["metrics"]["tokens"] for r in runs]
    turns = [r["metrics"]["turns"] for r in runs]
    successes = sum(1 for r in runs if r["metrics"]["success"])
    return {
        "version": version,
        "runs": len(runs),
        "success_rate": successes / len(runs),
        "score_mean": mean(scores),
        "score_var": pvariance(scores) if len(scores) > 1 else 0.0,
        "tokens_mean": mean(tokens),
        "turns_mean": mean(turns),
    }


def fmt(agg):
    return (
        "  runs=%d  success=%.0f%%  score=%.4f (var %.5f)  "
        "tokens=%.0f  turns=%.1f"
        % (
            agg["runs"],
            agg["success_rate"] * 100,
            agg["score_mean"],
            agg["score_var"],
            agg["tokens_mean"],
            agg["turns_mean"],
        )
    )


def cmd_compare(args):
    ledger = load_ledger(args.project)
    base = aggregate(ledger, args.base)
    cand = aggregate(ledger, args.candidate)
    for label, agg, name in (("BASE", base, args.base), ("CAND", cand, args.candidate)):
        if agg is None:
            raise SystemExit("ERROR: no runs found for %s (%s)." % (label, name))
    print("COMPARE %s vs %s" % (args.base, args.candidate))
    print("BASE " + fmt(base))
    print("CAND " + fmt(cand))
    d_score = cand["score_mean"] - base["score_mean"]
    d_success = cand["success_rate"] - base["success_rate"]
    d_tokens = cand["tokens_mean"] - base["tokens_mean"]
    d_turns = cand["turns_mean"] - base["turns_mean"]
    print("DELTA score=%+.4f success=%+.0f%% tokens=%+.0f turns=%+.1f"
          % (d_score, d_success * 100, d_tokens, d_turns))
    if d_score > 0 and d_success >= 0:
        print("VERDICT: KEEP candidate (primary metric improved). "
              "Run >=3 times and use `promote` once confirmed.")
    elif d_score == 0 and d_success == 0 and d_tokens < 0:
        print("VERDICT: OPTIONAL - equal quality, cheaper. Confirm stability first.")
    else:
        print("VERDICT: ROLL BACK candidate (no primary metric gain).")
    if min(base["runs"], cand["runs"]) < 3:
        print("WARNING: fewer than 3 runs per version; a single run is not "
              "evidence. Do not trust this result alone.")


def cmd_report(args):
    ledger = load_ledger(args.project)
    versions = sorted({r["version"] for r in ledger["runs"]})
    print("LEDGER: %d runs across %d versions" % (len(ledger["runs"]), len(versions)))
    print("CURRENT WINNER: %s" % (ledger.get("winner") or "(none)"))
    if not versions:
        return
    for version in versions:
        print("%s" % fmt(aggregate(ledger, version)))


def cmd_promote(args):
    ledger = load_ledger(args.project)
    agg = aggregate(ledger, args.version)
    if agg is None:
        raise SystemExit("ERROR: no runs found for version %s." % args.version)
    if agg["runs"] < 3:
        print("WARNING: promoting a version with fewer than 3 runs.")
    ledger["winner"] = args.version
    atomic_write_json(ledger_path(args.project), ledger)
    print("PROMOTED %s as current winner." % args.version)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Evaluation ledger for agentic-patterns-workflow"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="initialize ledger and tasks")
    p_init.add_argument("project", help="project root directory")
    p_init.add_argument("--tasks", type=int, default=20, help="number of eval task slots")
    p_init.add_argument("--force", action="store_true", help="overwrite existing ledger")
    p_init.set_defaults(func=cmd_init)

    p_rec = sub.add_parser("record", help="append one run")
    p_rec.add_argument("project")
    p_rec.add_argument("--version", required=True)
    p_rec.add_argument("--task-id", required=True)
    p_rec.add_argument("--score", type=float, required=True, help="0..1")
    p_rec.add_argument("--success", type=int, default=1, help="1 or 0")
    p_rec.add_argument("--tokens", type=int, default=0)
    p_rec.add_argument("--turns", type=int, default=0)
    p_rec.add_argument("--notes", default="")
    p_rec.set_defaults(func=cmd_record)

    p_cmp = sub.add_parser("compare", help="compare two versions")
    p_cmp.add_argument("project")
    p_cmp.add_argument("--base", required=True)
    p_cmp.add_argument("--candidate", required=True)
    p_cmp.set_defaults(func=cmd_compare)

    p_rep = sub.add_parser("report", help="aggregate report")
    p_rep.add_argument("project")
    p_rep.set_defaults(func=cmd_report)

    p_pro = sub.add_parser("promote", help="mark winner version")
    p_pro.add_argument("project")
    p_pro.add_argument("--version", required=True)
    p_pro.set_defaults(func=cmd_promote)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
