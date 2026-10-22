"""Run Scyther on the VANET SPDL model and summarize claim results.

Usage:
    python -m scyther.run_scyther [-r MAXRUNS]

Parses the Scyther XML report into the claim table backing the paper's
Fig. 3 (Section 5.3).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
BINARY = ROOT / "scyther" / "scyther-w32-v1.3.0" / "Scyther" / "scyther-w32.exe"
MODEL = HERE / "vanetqas.spdl"
OUT = HERE / "result.xml"


def run_scyther(max_runs: int = 3, model: Path = MODEL) -> Path:
    """Invoke the Scyther backend; returns the XML output path."""
    if not BINARY.exists():
        raise FileNotFoundError(f"Scyther binary not found: {BINARY}")
    cmd = [str(BINARY), f"-r{max_runs}", "-x", f"-o{OUT}", str(model)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if proc.returncode not in (0, -1) and not OUT.exists():
        raise RuntimeError(f"scyther failed: {proc.stderr or proc.stdout}")
    return OUT


def _text(elem: ET.Element | None) -> str:
    if elem is None:
        return ""
    return "".join(elem.itertext())


def parse_results(xml_path: Path = OUT) -> list[dict]:
    """Extract claim statuses from the Scyther XML report."""
    tree = ET.parse(xml_path)
    rows: list[dict] = []
    for cs in tree.getroot().findall("claimstatus"):
        claim_type = _text(cs.find("claimtype"))
        protocol = _text(cs.find("protocol"))
        role = _text(cs.find("role"))
        param = _text(cs.find("parameter"))
        failed = int(_text(cs.find("failed")) or 0)
        count = int(_text(cs.find("count")) or 0)
        rows.append({
            "claim": claim_type,
            "role": role,
            "param": param,
            "protocol": protocol,
            "result": "FAILED" if failed else "verified",
            "attacks": failed,
            "reached": count,
        })
    return rows


def print_summary(rows: list[dict]) -> bool:
    """Print a Fig. 3-style claim table; returns True if all verified."""
    width = max((len(r["role"]) + len(r["param"]) for r in rows), default=10) + 8
    print(f"{'Claim':<12} {'Role':<{width}} {'Result':<10} {'Attacks':>8}")
    print("-" * (width + 34))
    for r in rows:
        who = f"{r['role']}({r['param']})" if r["param"] else r["role"]
        print(f"{r['claim']:<12} {who:<{width}} {r['result']:<10} "
              f"{r['attacks']:>8}")
    failed = [r for r in rows if r["result"] != "verified"]
    print("-" * (width + 34))
    print(f"{len(rows) - len(failed)}/{len(rows)} claims verified "
          f"(no attack found)")
    return not failed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-r", "--max-runs", type=int, default=3,
                    help="Scyther max runs per pattern (default 3)")
    ap.add_argument("--no-run", action="store_true",
                    help="parse an existing result.xml only")
    args = ap.parse_args()

    if not args.no_run:
        print(f"Running Scyther (max runs = {args.max_runs}) on {MODEL.name}...")
        run_scyther(args.max_runs)
    rows = parse_results()
    ok = print_summary(rows)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
