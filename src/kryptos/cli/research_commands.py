"""Server, database and K4 research subcommand handlers (moved verbatim from ``kryptos.cli.main``)."""

from __future__ import annotations

import argparse
import os
import sys


def _is_loopback_bind(host: str) -> bool:
    """True for localhost and loopback IP literals; wildcard and other addresses are not loopback."""
    import ipaddress

    if host.strip().lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host.strip().strip("[]")).is_loopback
    except ValueError:
        return False


def cmd_serve(args: argparse.Namespace) -> int:
    """Run the Kryptos FastAPI server (turbovec RAG search over artifacts/)."""
    import uvicorn

    if not _is_loopback_bind(args.host) and not (os.environ.get("KRYPTOS_API_TOKEN") or "").strip():
        print(
            f"error: refusing to listen on {args.host} because KRYPTOS_API_TOKEN is not set.\n"
            "  A non-loopback bind exposes the API to the network and needs a shared token.\n"
            "  Fix: export KRYPTOS_API_TOKEN in this shell (Compose reads it from .env; "
            "on Render set it in the dashboard), "
            "or run with --host 127.0.0.1 for local use.",
            file=sys.stderr,
        )
        return 2

    uvicorn.run("kryptos.api.app:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def cmd_db_init(args: argparse.Namespace) -> int:
    """Create the kryptos Postgres/Neon tables if they do not exist."""
    try:
        from kryptos.db_schema import init_schema

        tables = init_schema()
    except (RuntimeError, ImportError) as exc:
        print(f"db-init failed: {exc}")
        return 1
    print(f"Ensured {len(tables)} tables: {', '.join(tables)}")
    return 0


def cmd_benchmark(args: argparse.Namespace) -> int:
    """Run attack-sweep benchmarks and write results.json/results.csv."""
    from kryptos.benchmarks import format_results_table, run_benchmarks

    names = [n.strip() for n in args.cases.split(",") if n.strip()] if args.cases else None
    rows = run_benchmarks(names=names, out_dir=args.out_dir)
    print(format_results_table(rows))
    print(f"\nResults written to {args.out_dir}/results.json and {args.out_dir}/results.csv")
    return 0


def cmd_ledger(args: argparse.Namespace) -> int:
    """Print the hypothesis ledger as Markdown tables or JSON."""
    import json as _json

    from kryptos.k4.hypothesis_ledger import ledger_markdown, ledger_summary

    print(_json.dumps(ledger_summary(), indent=2, default=str) if args.json else ledger_markdown())
    return 0


def cmd_frontier(args: argparse.Namespace) -> int:
    """Run the frontier suite and print a short verdict per check."""
    from kryptos.k4.frontier_checks import run_frontier_suite

    s = run_frontier_suite(artifact_path=args.out, heavy=not args.quick, include_dictionary=args.dictionary)
    rk = min(v["p_english"] for v in s["running_key_english"]["families"].values())
    print(f"running key from English text, best p_english:   {rk:.4f}")
    print(f"recurrence-key survivors (orders 1-7):           {sum(len(v) for v in s['recurrence_key'].values())}")
    ga = s["general_alphabet_periodic"]
    print(f"mixed plaintext alphabet, periods <= 12 passing: {[p for p in ga['mixed_plain_alphabet'] if p <= 12]}")
    dial = sum(n for f in s["dial_keys"].values() for n in f.values())
    print(f"dial-key survivors:                              {dial}")
    print(f"bearing routes: {s['bearing_routes']['mappings']} routes, survivors {s['bearing_routes']['survivors']}")
    hill4 = sum(r.get("invertible_matrices", 0) for r in s["hill_4x4"])
    print(f"Hill 4x4 invertible matrices fitting the cribs:  {hill4}")
    if "reconstruction" in s:
        r = s["reconstruction"]
        fits = sum(len(v) for v in r["periodic_1_48"].values()) + sum(r["columnar_period_1_48"].values())
        print(f"reconstruction: periodic / columnar fits:        {fits}")
    print(f"Artifact written to {args.out}")
    return 0


def cmd_crib_constraints(args: argparse.Namespace) -> int:
    """Run the crib-constraint suite and print a one-line verdict per test."""
    from kryptos.k4.crib_constraints import run_crib_constraint_suite

    summary = run_crib_constraint_suite(widths=range(2, args.max_width + 1), artifact_path=args.out)
    ctx = sum(len(v["survivors"]) for v in summary["ciphertext_autokey"].values())
    ptx = sum(len(v["survivors"]) for v in summary["plaintext_autokey"].values())
    lin = sum(len(v) for v in summary["linear_key"].values())
    dig = sum(1 for v in summary["digit_key"].values() if v["viable"])
    rk = sum(1 for fam in summary["running_key"].values() for v in fam.values() if v["exact"])
    print(f"ciphertext autokey survivors (>=2 constraints): {ctx}")
    print(f"plaintext autokey survivors (>=2 constraints):  {ptx}")
    print(f"linear key survivors:                            {lin}")
    print(f"digit-key alphabets viable:                      {dig}")
    print(f"running-key exact matches:                       {rk}")
    for w, r in summary["columnar_period"].items():
        low = {
            m: sum(n for fam in r[m].values() for p, n in fam.items() if int(p) <= 22)
            for m in ("sub_then_trans", "trans_then_sub")
        }
        print(f"columnar width {w} ({r['permutations']} orders), survivors at period <= 22: {low}")
    print(f"Artifact written to {args.out}")
    return 0


def cmd_keyspace_stats(args: argparse.Namespace) -> int:
    """Print a keyspace coverage heatmap and attack prioritisation table."""
    import json as _json

    from kryptos.provenance.search_space import SearchSpaceTracker

    tracker = SearchSpaceTracker()
    report = tracker.get_coverage_report(args.cipher)
    recs = tracker.get_priority_recommendations(top_n=args.top_n)

    if args.json:
        print(_json.dumps({"coverage": report, "recommendations": recs}, indent=2, default=str))
        return 0

    # Human-readable output
    print("\n=== Keyspace Coverage ===")
    for ct, data in report.get("cipher_types", {}).items():
        print(
            f"\n{ct}  (overall {data['overall_coverage']:.1f}%  |  "
            f"{data['total_explored']:,}/{data['total_size']:,} explored)"
        )
        for r in data.get("regions", []):
            bar_fill = int(r["coverage_percent"] / 5)
            bar = "#" * bar_fill + "." * (20 - bar_fill)
            print(
                f"  {r['region']:20s} [{bar}] {r['coverage_percent']:5.1f}%  "
                f"({r['explored_count']:,}/{r['total_size']:,})"
            )

    if not report.get("cipher_types"):
        print("  (no regions registered yet — run a campaign to populate)")

    print("\n=== Priority Recommendations ===")
    if not recs:
        print("  (no data yet)")
    for i, rec in enumerate(recs, 1):
        print(
            f"  {i}. [{rec['cipher_type']} / {rec['region']}]  score={rec['adjusted_score']:.1f}  "
            f"coverage={rec['coverage']:.1f}%"
        )
        print(f"     {rec['reason']}  |  tried_keys={rec['tried_key_count']}")
    print()
    return 0
