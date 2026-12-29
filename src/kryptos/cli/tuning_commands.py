"""Tuning and SPY subcommand handlers (moved verbatim from ``kryptos.cli.main``)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from kryptos.k4 import scoring as k4_scoring
from kryptos.k4.report import write_condensed_report, write_top_candidates_markdown
from kryptos.k4.tuning import pick_best_weight_from_rows, run_crib_weight_sweep, tiny_param_sweep
from kryptos.k4.tuning.artifacts import end_to_end_process
from kryptos.k4.tuning.crib_sweep import WeightSweepRow
from kryptos.log_setup import setup_logging
from kryptos.spy import extract as spy_module_extract
from kryptos.tuning import spy_eval


def _load_samples(path: Path) -> list[str]:
    if not path or not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def cmd_tuning_crib_weight_sweep(args: argparse.Namespace) -> int:
    logger = setup_logging(logger_name="kryptos.cli")
    weights = [float(w) for w in args.weights.split(",") if w.strip()]
    cribs = [c.strip().upper() for c in args.cribs.split(",") if c.strip()]
    samples = _load_samples(Path(args.samples)) if args.samples else None
    rows = run_crib_weight_sweep(samples=samples, cribs=cribs, weights=weights)
    if args.json:
        print(json.dumps([r.__dict__ for r in rows], indent=2))
    else:
        for r in rows:
            logger.info("weight=%s delta=%+.3f sample='%s'", r.weight, r.delta, r.sample[:60])
    return 0


def cmd_tuning_pick_best(args: argparse.Namespace) -> int:
    setup_logging(logger_name="kryptos.cli")
    if not args.csv.exists():
        print(json.dumps({"error": "csv_not_found", "path": str(args.csv)}))
        return 2
    import csv

    rows: list[WeightSweepRow] = []
    with args.csv.open("r", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        next(reader, None)
        for row in reader:
            if len(row) < 5:
                continue
            try:
                w = float(row[0])
                baseline = float(row[2])
                with_cribs = float(row[3])
                delta = float(row[4])
            except ValueError:
                continue
            rows.append(
                WeightSweepRow(
                    weight=w,
                    sample=row[1],
                    baseline=baseline,
                    with_cribs=with_cribs,
                    delta=delta,
                ),
            )
    best = pick_best_weight_from_rows(rows)
    print(json.dumps({"best_weight": best}))
    return 0


def cmd_tuning_summarize_run(args: argparse.Namespace) -> int:
    setup_logging(logger_name="kryptos.cli")
    if not args.run_dir.exists() or not args.run_dir.is_dir():
        print(json.dumps({"error": "run_dir_not_found", "path": str(args.run_dir)}))
        return 2
    res = end_to_end_process(args.run_dir, write=not args.no_write)
    print(json.dumps(res, indent=2))
    return 0


def cmd_tuning_tiny_param_sweep(_args: argparse.Namespace) -> int:
    setup_logging(logger_name="kryptos.cli")
    rows = tiny_param_sweep()
    print(json.dumps(rows, indent=2))
    return 0


def cmd_tuning_holdout_score(args: argparse.Namespace) -> int:
    setup_logging(logger_name="kryptos.cli")
    holdout_samples = [
        "IN THE QUIET AFTERNOON THE SHADOWS GREW LONG ON THE FLOOR",
        "THE SECRET MESSAGE WAS HIDDEN IN PLAIN SIGHT AMONG THE TEXT",
    ]
    chosen_w = float(args.weight)
    rows = []
    for s in holdout_samples:
        base = k4_scoring.combined_plaintext_score(s)
        withc = k4_scoring.combined_plaintext_score_with_external_cribs(s, external_cribs=[], crib_weight=chosen_w)
        rows.append({"sample": s, "base": base, "with": withc, "delta": withc - base})

    mean_delta = sum(r["delta"] for r in rows) / len(rows) if rows else None
    out = {"weight": chosen_w, "mean_delta": mean_delta, "rows": rows}
    if args.no_write:
        print(json.dumps(out, indent=2))
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    import csv

    with args.out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["sample", "base", "with", "delta"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(json.dumps(out, indent=2))
    if not getattr(args, "quiet", False):
        print(str(args.out))
    return 0


def cmd_spy_eval(args: argparse.Namespace) -> int:
    setup_logging(logger_name="kryptos.cli")
    thresholds = [float(t) for t in args.thresholds.split(",") if t.strip()]
    eval_res = spy_eval.evaluate(args.labels, args.runs, thresholds=thresholds)
    best = spy_eval.select_best_threshold(args.labels, args.runs, thresholds)
    out = {
        "thresholds": {f"{th:.2f}": {"precision": p, "recall": r, "f1": f1} for th, (p, r, f1) in eval_res.items()},
        "best_threshold": best,
    }
    print(json.dumps(out, indent=2))
    return 0


def cmd_spy_extract(args: argparse.Namespace) -> int:
    setup_logging(logger_name="kryptos.cli")
    tokens_by_run = {}
    for run_dir in args.runs.iterdir():
        if run_dir.is_dir() and run_dir.name.startswith("run_"):
            matches = spy_module_extract(min_conf=args.min_conf, run_dir=run_dir)
            if matches:
                tokens_by_run[run_dir.name] = sorted({t for m in matches for t in m.tokens})
    print(json.dumps({"min_conf": args.min_conf, "extracted": tokens_by_run}, indent=2))
    return 0


def cmd_tuning_report(args: argparse.Namespace) -> int:
    setup_logging(logger_name="kryptos.cli")
    if not args.run_dir.exists() or not args.run_dir.is_dir():
        print(json.dumps({"error": "run_dir_not_found", "path": str(args.run_dir)}))
        return 2
    condensed_path = write_condensed_report(args.run_dir)
    md_path = None
    if not args.no_markdown:
        md_path = write_top_candidates_markdown(args.run_dir, top_n=args.top_n)
    out = {"condensed_csv": str(condensed_path), "markdown": str(md_path) if md_path else None}
    print(json.dumps(out, indent=2))
    return 0
