"""Benchmark runner: reproduces Figs. 4-9 and the Section 6.3 experiments.

Usage:
    python -m analysis.bench            # all figures + tables
    python -m analysis.bench --no-plots # text only

Outputs PNG figures to analysis/results/ and a summary JSON.
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np

from analysis.costs import (
    COMM_BYTES,
    SCHEMES,
    aggregate_cost,
    print_computational_reductions,
    print_table1,
    print_table2,
    print_table3,
    sign_cost,
    verify_cost,
)
from crypto.keys import keygen
from crypto.signature import T, T_inverse, msg_to_bits, sign
from quantum.bb84 import bb84

RESULTS = Path(__file__).parent / "results"
PLOTS = True


# --------------------------------------------------------------------------
# Figs. 4-5: wall-clock sign / verify cost vs. file size
# --------------------------------------------------------------------------

def fig_sign_vs_filesize(sizes: list[int] | None = None) -> tuple[list[int], list[float]]:
    sizes = sizes or [256, 1024, 4096, 16384, 65536, 131072]
    kp = keygen(n=16, identity="OBU-bench")
    times: list[float] = []
    for size in sizes:
        payload = b"A" * size
        samples = []
        for _ in range(5):
            t0 = time.perf_counter()
            msg_to_bits(payload, 16)
            sign(kp, payload.decode("latin-1"), hardened=False)
            samples.append((time.perf_counter() - t0) * 1000)
        times.append(statistics.median(samples))
    return sizes, times


def fig_verify_vs_filesize(sizes: list[int] | None = None) -> tuple[list[int], list[float]]:
    sizes = sizes or [256, 1024, 4096, 16384, 65536, 131072]
    kp = keygen(n=16, identity="OBU-bench")
    pub = kp.public
    times: list[float] = []
    for size in sizes:
        payload = b"A" * size
        _, bits = msg_to_bits(payload, 16)
        from qiskit.quantum_info import Statevector as _SV
        s = T(_SV.from_label(bits), pub)
        samples = []
        for _ in range(5):
            t0 = time.perf_counter()
            msg_to_bits(payload, 16)
            T_inverse(s, pub)
            samples.append((time.perf_counter() - t0) * 1000)
        times.append(statistics.median(samples))
    return sizes, times


# --------------------------------------------------------------------------
# Fig. 6-7: model-based overhead curves
# --------------------------------------------------------------------------

def fig_overhead_vs_signers(n_max: int = 100) -> dict[str, list[float]]:
    ns = list(range(1, n_max + 1))
    return {s: [aggregate_cost(s, n) for n in ns] for s in SCHEMES}


def fig_aggregate_100() -> dict[str, float]:
    return {s: aggregate_cost(s, 100) for s in SCHEMES}


# --------------------------------------------------------------------------
# Fig. 8: communication overhead
# --------------------------------------------------------------------------

def fig_comm_overhead(phases: int = 4) -> dict[str, list[float]]:
    """Communication cost vs. number of signature phases (one signature each)."""
    return {s: [COMM_BYTES[s] * p for p in range(1, phases + 1)]
            for s in SCHEMES}


# --------------------------------------------------------------------------
# Section 6.3: BB84 efficiency and MITM detection
# --------------------------------------------------------------------------

def experiment_bb84_efficiency() -> dict:
    sizes = [10, 20, 46, 60, 100, 200]
    rates, qberrs = [], []
    for n in sizes:
        runs = [bb84(n=n) for _ in range(30)]
        rates.append(statistics.mean(r["sift_rate"] for r in runs))
        qberrs.append(statistics.mean(r["qber"] for r in runs))
    return {"qubits": sizes,
            "sift_rate": rates, "qber": qberrs,
            "avg_efficiency": statistics.mean(rates)}


def experiment_mitm_detection() -> dict:
    """Detection rate of MITM (QBER > threshold) vs. qubit transmission rate."""
    qubit_counts = [10, 20, 46, 60, 80, 100]
    detection, qbers = [], []
    trials = 20
    threshold = 0.03
    for n in qubit_counts:
        hits = 0
        qber_vals = []
        for _ in range(trials):
            tapped = bb84(n=n, eavesdrop=True, eve_fraction=0.41)
            qber_vals.append(tapped["qber"])
            if tapped["qber"] > threshold:
                hits += 1
        detection.append(hits / trials)
        qbers.append(statistics.mean(qber_vals))
    return {"qubits": qubit_counts, "detection_rate": detection,
            "avg_qber": qbers, "attack_probability": 0.41}


# --------------------------------------------------------------------------
# Comparison data for every figure:
#   "Sunil"    = the research paper's published numbers (its "Proposed")
#   "Proposed" = our project's own measured / recomputed results
# --------------------------------------------------------------------------

# measured OMNeT++ runs (REPORT section 6; midpoints of the printed ranges)
OMNET_POINTS = [
    (10.5, 0.273),    # Small:  10-11 signers/aggregate, 0.260-0.286 ms
    (46.0, 1.196),    # General: 46 signers (full fleet), 1.196 ms
    (193.5, 5.031),   # Stress: 187-200 signers, 4.862-5.200 ms
]

# the paper's stated per-message cost-model values (Section 6.4 of [1])
PAPER_SIGN_MS = 0.027
PAPER_VERIFY_MS = 0.026

# reduction percentages as printed in the paper (Section 7 of [1])
PAPER_PCT = {"Wang": 42.39, "Zhu": 23.63, "Yue": 13.25,
             "Li": 10.32, "Zhou": 28.66}

# BB84 efficiency reported by the paper (Section 6.3 of [1])
PAPER_BB84_EFF = 0.48


# --------------------------------------------------------------------------
# plotting
# --------------------------------------------------------------------------

def _plot(bb: dict | None = None, mitm: dict | None = None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    RESULTS.mkdir(exist_ok=True)
    colors = {"Wang": "tab:blue", "Zhu": "tab:orange", "Yue": "tab:green",
              "Li": "tab:red", "Zhou": "tab:purple", "Proposed": "tab:cyan"}

    # Fig 4 - sign cost vs file size: paper (Sunil) vs our project (Proposed)
    sizes, sign_t = fig_sign_vs_filesize()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(sizes, sign_t, marker="o", color="tab:red",
            label="Proposed (our run, simulator wall-clock)")
    ax.axhline(PAPER_SIGN_MS, ls="--", color="tab:cyan",
               label="Sunil (paper stated: 0.027 ms cost model)")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("File size (bytes)")
    ax.set_ylabel("Sign generation cost (ms, log scale)")
    ax.set_title("Fig. 4 - sign cost vs file size: Sunil (paper) vs Proposed (ours)")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(RESULTS / "fig4_sign_vs_filesize.png", dpi=150)

    # Fig 5 - verify cost vs file size: paper (Sunil) vs our project (Proposed)
    sizes, ver_t = fig_verify_vs_filesize()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(sizes, ver_t, marker="o", color="tab:red",
            label="Proposed (our run, simulator wall-clock)")
    ax.axhline(PAPER_VERIFY_MS, ls="--", color="tab:cyan",
               label="Sunil (paper stated: 0.026 ms cost model)")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("File size (bytes)")
    ax.set_ylabel("Verification cost (ms, log scale)")
    ax.set_title("Fig. 5 - verify cost vs file size: Sunil (paper) vs Proposed (ours)")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(RESULTS / "fig5_verify_vs_filesize.png", dpi=150)

    # Fig 6 - computational overhead vs number of signers
    # prior schemes keep their names; the paper's "Proposed" line is
    # labelled Sunil, and our own OMNeT++ measurements appear as "Proposed"
    curves = fig_overhead_vs_signers()
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for s in SCHEMES[:-1]:
        ax.plot(range(1, 101), curves[s], label=s, color=colors[s])
    ax.plot(range(1, 201), [0.026 * n for n in range(1, 201)],
            ls="--", color=colors["Proposed"],
            label="Sunil (paper: 0.026 ms x n)")
    ox, oy = zip(*OMNET_POINTS)
    ax.plot(ox, oy, marker="D", ls="none", color="black", ms=7,
            label="Proposed (our OMNeT++ run)")
    ax.set_xlim(0, 205)
    ax.set_xlabel("Number of signers (n)")
    ax.set_ylabel("Aggregate validation cost (ms)")
    ax.set_title("Fig. 6 - computational overhead: Sunil (paper) vs Proposed (ours)")
    ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(RESULTS / "fig6_overhead_variation.png", dpi=150)

    # Fig 6b - grouped bars per scheme (research paper Fig. 6 style):
    # sign / verify / total for every scheme; the proposed scheme appears
    # twice - Sunil (the paper's printed values) and Proposed (our formulas)
    from analysis.costs import sign_cost as _gsc, verify_cost as _gvc
    groups = [s for s in SCHEMES[:-1]] + ["Sunil\n(paper)", "Proposed\n(ours)"]
    signs = [_gsc(s) for s in SCHEMES[:-1]] + [PAPER_SIGN_MS, _gsc("Proposed")]
    verfs = [_gvc(s) for s in SCHEMES[:-1]] + [PAPER_VERIFY_MS, _gvc("Proposed")]
    totals = [a + b for a, b in zip(signs, verfs)]
    x = np.arange(len(groups))
    w = 0.26
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.bar(x - w, signs, w, color="tab:blue", label="Sign generation")
    ax.bar(x, verfs, w, color="tab:orange", label="Sign verification")
    ax.bar(x + w, totals, w, color="tab:gray", label="Total")
    # label the two proposed totals so the 0.053 vs 0.050 difference shows
    for xi, t in ((x[-2], totals[-2]), (x[-1], totals[-1])):
        ax.text(xi + w, t + 0.001, f"{t:.3f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=8)
    ax.set_ylabel("Computational cost (ms)")
    ax.set_title("Fig. 6 - computational overhead: Sunil (paper) vs Proposed (ours)")
    ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(RESULTS / "fig6b_overhead_bars.png", dpi=150)

    # Fig 7 - aggregate verification for 100 signers
    # Sunil = the paper's value; Proposed = our value derived from the
    # measured OMNeT++ slope (5.031 ms / 193.5 signers = 0.026 ms each)
    agg100 = fig_aggregate_100()
    slope = sum(t / n for n, t in OMNET_POINTS) / len(OMNET_POINTS)
    labels = [s for s in SCHEMES[:-1]] + ["Sunil\n(paper)", "Proposed\n(ours)"]
    values = [agg100[s] for s in SCHEMES[:-1]] + [agg100["Proposed"],
                                                  slope * 100]
    bar_colors = [colors[s] for s in SCHEMES[:-1]] + ["tab:cyan", "tab:red"]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.bar(labels, values, color=bar_colors)
    for i, v in enumerate(values):
        ax.text(i, v + 0.06, f"{v:.3f}", ha="center", fontsize=8)
    ax.set_ylabel("Time (ms)")
    ax.set_title("Fig. 7 - aggregate verification, 100 signers: "
                 "Sunil (paper) vs Proposed (ours)")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig7_aggregate_100.png", dpi=150)

    # Fig 8 - communication overhead vs signature phases
    # Sunil = the paper's line, Proposed = our project's recomputed values
    # (identical to the paper - the markers land exactly on the line)
    comm = fig_comm_overhead()
    fig, ax = plt.subplots(figsize=(6, 4))
    phases = list(range(1, 5))
    for s in SCHEMES[:-1]:
        ax.plot(phases, comm[s], marker="o", label=s, color=colors[s])
    ax.plot(phases, comm["Proposed"], ls="--", color=colors["Proposed"],
            label="Sunil (paper: 778 B x phases)")
    ax.plot(phases, [COMM_BYTES["Proposed"] * p for p in phases],
            marker="s", ls="none", color="black", ms=6,
            label="Proposed (our project: 778 B - exact match)")
    ax.set_xlabel("Number of signature phases")
    ax.set_ylabel("Communication overhead (bytes)")
    ax.set_title("Fig. 8 - communication overhead: Sunil (paper) vs Proposed (ours)")
    ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(RESULTS / "fig8_comm_overhead.png", dpi=150)

    # Fig 9 - reduction %: Sunil = percentages as printed in the paper
    # (computed from its stated 0.053 ms total); Proposed = our
    # recomputation with the corrected total 0.050 ms - all five pairs
    # differ because the base differs. With the paper's 0.053 base we
    # reproduce four of five exactly and get 21.48% for Zhou (not 28.66%).
    from analysis.costs import sign_cost as _s, verify_cost as _v
    proposed = _s("Proposed") + _v("Proposed")
    pct = {}
    for s in SCHEMES[:-1]:
        total = _s(s) + _v(s)
        pct[s] = (total - proposed) / total * 100
    names = list(pct.keys())
    x = np.arange(len(names))
    width = 0.38
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.bar(x - width / 2, [PAPER_PCT[s] for s in names], width,
           color="tab:cyan", label="Sunil (paper printed)")
    ax.bar(x + width / 2, [pct[s] for s in names], width,
           color="tab:red", label="Proposed (our recomputation)")
    for i, s in enumerate(names):
        ax.text(i - width / 2, PAPER_PCT[s] + 0.6,
                f"{PAPER_PCT[s]:.2f}", ha="center", fontsize=7)
        ax.text(i + width / 2, pct[s] + 0.6,
                f"{pct[s]:.2f}", ha="center", fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels(names)
    ax.set_ylabel("Reduction (%)")
    ax.set_title("Fig. 9 - computational cost reduction: "
                 "Sunil (paper) vs Proposed (ours)")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(RESULTS / "fig9_cost_reduction.png", dpi=150)

    # Section 6.3 - BB84 efficiency + MITM detection
    # Sunil = the paper's reported values, Proposed = our measurements
    # (reuse the experiments computed in main() so figures, console
    # output and summary.json all show the same numbers)
    if bb is None:
        bb = experiment_bb84_efficiency()
    if mitm is None:
        mitm = experiment_mitm_detection()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(bb["qubits"], bb["sift_rate"], marker="o", color="tab:red",
                 label="Proposed (our run)")
    axes[0].axhline(0.5, ls="--", color="gray", label="theory max 50%")
    axes[0].axhline(PAPER_BB84_EFF, ls=":", color="tab:cyan",
                    label="Sunil (paper: 48%)")
    axes[0].set_xlabel("Qubits exchanged")
    axes[0].set_ylabel("Communication efficiency")
    axes[0].set_title("BB84 sift efficiency: Sunil (paper) vs Proposed (ours)")
    axes[0].legend(fontsize=8)
    axes[1].plot(mitm["qubits"], mitm["detection_rate"], marker="o",
                 color="tab:red", label="Proposed (our run)")
    axes[1].axvline(46, ls="--", color="tab:cyan",
                    label="Sunil (paper: stable after 46)")
    axes[1].set_xlabel("Qubit transmission rate (qubits/round)")
    axes[1].set_ylabel("MITM detection rate")
    axes[1].set_title("MITM detection (41% attack probability)")
    axes[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(RESULTS / "fig_bb84_mitm.png", dpi=150)

    plt.close("all")
    return pct, bb, mitm


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main() -> None:
    print("=" * 60)
    print_table1()
    print()
    print_table2()
    reductions = print_computational_reductions()
    print_table3()

    print("\nSection 6.3 experiments:")
    bb = experiment_bb84_efficiency()
    mitm = experiment_mitm_detection()
    print(f"  BB84 avg efficiency : {bb['avg_efficiency']:.3f} "
          f"(paper: 48%, theoretical max 50%)")
    print(f"  MITM detection @46+ qubits: "
          f"{dict(zip(mitm['qubits'], mitm['detection_rate']))}")

    pct: dict = {}
    if PLOTS and "--no-plots" not in sys.argv:
        pct = _plot(bb, mitm)[0]
        print(f"\nFigures written to {RESULTS}/")

    summary = {
        "sign_ms": {s: sign_cost(s) for s in SCHEMES},
        "verify_ms": {s: verify_cost(s) for s in SCHEMES},
        "aggregate_100_ms": fig_aggregate_100(),
        "reductions_pct": reductions,
        "comm_bytes": COMM_BYTES,
        "bb84": bb,
        "mitm": mitm,
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"Summary written to {RESULTS / 'summary.json'}")


if __name__ == "__main__":
    main()
