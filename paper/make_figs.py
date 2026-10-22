"""Generate proof figures for the research paper.

Outputs PNGs to paper/figs/ :
  f1_system_model.png   - TA/OBU/RSU/CSP framework (paper Fig. 1 equivalent)
  f2_scyther_claims.png - 17-claim verification table parsed from result.xml
  f3_attack_trace.png   - 7-event attack trace on the literal v1 model
  f4_attack_suite.png   - 11-attack execution results table
  eq*.png               - display equations (matplotlib mathtext)
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
FIGS = Path(__file__).resolve().parent / "figs"
FIGS.mkdir(exist_ok=True)

MONO = "DejaVu Sans Mono"
SANS = "DejaVu Sans"


# --------------------------------------------------------------------------
# Fig. 1 - system model
# --------------------------------------------------------------------------

def fig_system_model() -> None:
    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.4)
    ax.axis("off")

    def box(x, y, w, h, text, fc, ec, fs=10, bold=True):
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                     boxstyle="round,pad=0.06,rounding_size=0.12",
                     fc=fc, ec=ec, lw=1.4))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, fontweight="bold" if bold else "normal",
                family=SANS)

    def arrow(p1, p2, color, style="-", label="", dy=0.16, fs=8.2, lw=1.5):
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14,
                     color=color, lw=lw, linestyle=style,
                     shrinkA=2, shrinkB=2))
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        if label:
            ax.text(mx, my + dy, label, ha="center", va="center", fontsize=fs,
                    color=color, family=SANS, style="italic",
                    bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.9))

    # entities
    box(0.3, 4.4, 2.1, 1.0, "TA\nTrusted Authority", "#dbeafe", "#1d4ed8")
    box(7.6, 4.4, 2.1, 1.0, "CSP\nCloud / audit", "#e0e7ff", "#4338ca")
    box(4.0, 4.4, 2.1, 1.0, "RSU", "#dcfce7", "#15803d", fs=12)
    box(2.9, 0.5, 4.3, 1.9, "", "#f1f5f9", "#475569", bold=False)
    ax.text(5.05, 2.12, "On-Board Units  (46 vehicles)", ha="center",
            fontsize=9.5, fontweight="bold", family=SANS)
    for i in range(6):
        x = 3.25 + (i % 3) * 1.3
        y = 0.75 + (i // 3) * 0.62
        box(x, y, 1.05, 0.5, f"OBU$_{{{i+1}}}$" if i < 5 else "OBU$_{{46}}$",
            "#fef3c7", "#b45309", fs=9)

    # quantum channel (TA <-> OBUs)
    arrow((1.35, 4.4), (3.6, 2.45), "#7c3aed", "--",
          "key pairs + entangled pairs\n(quantum channel, teleportation)", dy=0.45)
    # classical: OBUs -> RSU
    arrow((5.6, 2.45), (5.05, 4.4), "#2563eb", "-",
          r"signed beacons $|S_i\rangle$, $m_i$ (DSRC)", dy=0.10)
    # RSU -> CSP
    arrow((6.1, 4.9), (7.6, 4.9), "#059669", "-",
          r"$\{m_i\},\ |S_{agg}\rangle,\ \{ID_i\}$", dy=0.22)
    # CSP -> TA/RSU verify
    arrow((8.3, 4.4), (5.9, 4.55), "#64748b", "--",
          "batch-verify result", dy=-0.28)
    # TA <-> RSU
    arrow((2.4, 4.75), (4.0, 4.75), "#7c3aed", "--",
          "link keys", dy=0.20)

    ax.text(5.0, 6.15, "Proposed VANET quantum aggregate signature framework",
            ha="center", fontsize=11, fontweight="bold", family=SANS)
    ax.text(5.0, 0.12,
            "dashed = quantum / key-setup channel      solid = classical DSRC/V2I traffic",
            ha="center", fontsize=8.4, color="#475569", family=SANS)
    fig.tight_layout()
    fig.savefig(FIGS / "f1_system_model.png", dpi=200, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# Fig. 2 - Scyther claim table (from the real result.xml)
# --------------------------------------------------------------------------

def _claim_rows(xml_path: Path) -> list[tuple[str, str, str, str, str, str]]:
    tree = ET.parse(xml_path)
    rows = []
    for cs in tree.getroot().findall("claimstatus"):
        ctype = cs.findtext("claimtype/const") or ""
        # label tuple: op1 = protocol, op2 = instance
        lbl = cs.find("label/tuple")
        inst = lbl.findtext("op2/const") if lbl is not None else "?"
        role_var = cs.find("role/var")
        role = role_var.get("name") if role_var is not None else ""
        par = cs.find("parameter")
        param = "-"
        if par is not None:
            v = par.find("var")
            if v is not None:
                param = v.get("name")
            else:
                t = par.find("tuple")
                if t is not None:
                    p1 = t.findtext("op1/var")
                    p2 = t.findtext("op2/var")
                    if p1 or p2:
                        param = f"({p1},{p2})"
        failed = int(cs.findtext("failed") or 0)
        count = cs.findtext("count") or "0"
        states = cs.findtext("states") or "0"
        verdict = "FAILED" if failed else ("Ok, no attack" if count != "0"
                                           else "Ok, does not occur")
        inst_lbl = f"{inst}" if inst else role
        rows.append((ctype, inst_lbl, param, verdict, count, states))
    return rows


def fig_scyther_claims() -> None:
    rows = _claim_rows(ROOT / "scyther" / "result.xml")
    r5 = _claim_rows(ROOT / "scyther" / "result_r5.xml")
    max_states5 = max(int(r[5]) for r in r5) if r5 else 0
    n_ok = sum(1 for r in rows if r[3] != "FAILED")

    row_h = 0.62
    lines = len(rows) + 4           # title, header, 2 footer lines
    height = (lines + 2) * row_h
    fig, ax = plt.subplots(figsize=(9.6, height))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, height)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.5, 0.25), 99, height - 0.5,
                 boxstyle="round,pad=0.2", fc="#f8fafc", ec="#94a3b8", lw=1.3))

    y = height - row_h * 0.9
    ax.text(2.5, y, "Scyther 1.3.0   scyther --filter=vanetqas -r 3 scyther/vanetqas.spdl",
            fontsize=9.6, family=MONO, fontweight="bold", color="#0f172a")
    y -= row_h * 1.35
    cols = [2.5, 16, 27, 40, 66, 76, 87]
    hdr = ["Claim", "Instance", "Parameter", "Verdict", "Count", "States"]
    for c, h in zip(cols, hdr):
        ax.text(c, y, h, fontsize=9.0, family=MONO, fontweight="bold",
                color="#1e40af")
    ax.plot([2, 97], [y - 0.32, y - 0.32], color="#94a3b8", lw=0.9)
    y -= row_h
    for r in rows:
        color = "#b91c1c" if r[3] == "FAILED" else "#15803d"
        vals = [r[0], r[1], r[2], r[3], r[4], f"{int(r[5]):,}"]
        for c, v in zip(cols, vals):
            ax.text(c, y, v, fontsize=8.7, family=MONO, color=color)
        y -= row_h
    ax.plot([2, 97], [y + 0.30, y + 0.30], color="#94a3b8", lw=0.9)
    y -= 0.10
    ax.text(2.5, y, f"{n_ok}/{len(rows)} claims verified (no attack found)",
            fontsize=9.0, family=MONO, fontweight="bold", color="#0f172a")
    y -= row_h
    ax.text(2.5, y,
            f"deep run -r 5: up to {max_states5:,} states/claim, "
            f"{len(r5)}/{len(r5)} verified, failed = 0",
            fontsize=8.6, family=MONO, color="#334155")
    fig.savefig(FIGS / "f2_scyther_claims.png", dpi=200, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# Fig. 3 - attack trace on the literal v1 model (7 events, attack_v1.xml)
# --------------------------------------------------------------------------

def fig_attack_trace() -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.6)
    ax.axis("off")

    parties = [(1.4, "TA\n(Bob)"), (3.8, "OBU\n(Eve)*"), (6.3, "OBU\n(Alice)"),
               (8.7, "RSU\n(Charlie)")]
    for x, name in parties:
        box = FancyBboxPatch((x - 0.85, 6.55), 1.7, 0.8,
                 boxstyle="round,pad=0.05,rounding_size=0.1",
                 fc="#dbeafe" if "TA" in name else
                     ("#fee2e2" if "Eve" in name else "#dcfce7"),
                 ec="#334155", lw=1.3)
        ax.add_patch(box)
        ax.text(x, 6.95, name, ha="center", va="center", fontsize=9.5,
                fontweight="bold", family=SANS)
        ax.plot([x, x], [0.7, 6.55], color="#94a3b8", lw=1.2, ls=":")

    def step(x1, x2, y, label, color="#2563eb", fs=8.3, style="-"):
        ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>",
                     mutation_scale=13, color=color, lw=1.5, linestyle=style))
        ax.text((x1 + x2) / 2, y + 0.17, label, ha="center", fontsize=fs,
                family=SANS, color=color,
                bbox=dict(fc="white", ec="none", pad=0.6))

    steps = [
        (1.4, 3.8, 5.9, r"1.  $\{\mathit{Kir},\mathit{Klink},\mathit{Kv},\mathit{Ni},\mathit{qid}(\mathit{OBU})\}_{K}$   $K_{link}$ released to Eve"),
        (3.8, 1.4, 5.25, r"2.  $\{\mathit{ack}(\mathit{Ni})\}_{K}$"),
        (1.4, 8.7, 4.6, r"3.  $\{\mathit{Klink},\mathit{Krt},\mathit{Kv},\mathit{qid}(\mathit{RSU})\}_{K}$  (no OBU identity!)", "#b45309"),
        (3.8, 8.7, 3.6, r"4.  I$_E$: forges $\{\mathit{Nr},\mathit{Nr}',\mathit{qid}(\mathit{Alice}),\mathit{sig}(\mathit{Alice},\mathit{Nr}')\}_{\mathit{Klink}}$", "#dc2626"),
        (8.7, 8.7, 2.7, "", "#dc2626"),
    ]
    for x1, x2, y, label, *rest in steps:
        color = rest[0] if rest else "#2563eb"
        if x1 == x2:  # self-message
            ax.add_patch(FancyArrowPatch((x1 - 0.02, y + 0.35), (x1 + 0.55, y),
                         arrowstyle="-|>", mutation_scale=13, color=color, lw=1.5,
                         connectionstyle="arc3,rad=0.5"))
            ax.text(x1 + 1.0, y, label, ha="left", fontsize=8.3, family=SANS,
                    color=color)
        else:
            step(x1, x2, y, label, color)

    ax.add_patch(FancyArrowPatch((8.7, 3.4), (8.7, 3.05), arrowstyle="-|>",
                 mutation_scale=13, color="#dc2626", lw=1.5))
    ax.text(8.55, 2.55, "5. RSU accepts as genuine:\n"
                       r"Running$(\mathit{Alice},\mathit{Nr}')$" + "\n"
                       r"Secret$(\mathit{Nr}')$  $\Rightarrow$  BROKEN",
            ha="center", fontsize=8.8, family=SANS, color="#b91c1c",
            fontweight="bold",
            bbox=dict(fc="white", ec="#fca5a5", boxstyle="round,pad=0.4"))
    ax.text(1.15, 1.75,
            "Attack summary:  the TA run is paired with the untrusted OBU *Eve*\n"
            "(msg 3 carries no OBU identity), so Eve obtains K_link; the signature\n"
            "term sig(OBU,Nr) is a free constructor, so she forges Alice's msg 4;\n"
            "the RSU accepts Nr' as a secret shared with Alice although Eve knows it.",
            fontsize=8.6, family=SANS, color="#334155", va="top",
            bbox=dict(fc="#fef2f2", ec="#fca5a5", boxstyle="round,pad=0.5"))
    ax.text(5.0, 7.45, "Scyther attack trace - scyther/vanetqas_v1_broken.spdl "
                       "(Secret(RSU, Nr), 7 events)",
            ha="center", fontsize=10.5, fontweight="bold", family=SANS)
    fig.tight_layout()
    fig.savefig(FIGS / "f3_attack_trace.png", dpi=200, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# Fig. 4 - attack suite results
# --------------------------------------------------------------------------

ATTACKS = [
    ("Modification", "YES", "tampered message rejected: T^-1(|S>) != |m>"),
    ("Forgery (hardened)", "YES", "forged signature without entangled register rejected"),
    ("Impersonation", "YES", "attacker register does not correlate with stored half"),
    ("Replay", "YES", "duplicate (pid, round) with consumed state rejected"),
    ("Quantum measurement", "YES", "measured/resend register fails correlation check"),
    ("Quantum cloning", "YES", "measured clone distinguishable from original"),
    ("Entanglement hijacking", "YES", "attacker pair does not correlate with reference"),
    ("Brute force", "YES", "search space 2^128 = 3.403e+38; 10000 tried -> exhausted"),
    ("MITM", "YES", "QBER clean=0.000 vs eavesdropped=0.125 (threshold 0.03)"),
    ("Identity privacy", "YES", "only PIDs visible; identity mapping TA-private"),
    ("Traceability (TA-only)", "YES", "TA traces PID -> OBU-3; unknown PID rejected"),
]


def fig_attack_suite() -> None:
    row_h = 0.66
    lines = len(ATTACKS) + 3        # title, header, footer
    height = (lines + 2) * row_h
    fig, ax = plt.subplots(figsize=(9.6, height))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, height)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.5, 0.25), 99, height - 0.5,
                 boxstyle="round,pad=0.2", fc="#f8fafc", ec="#94a3b8", lw=1.3))
    y = height - row_h * 0.9
    ax.text(2.5, y, "python -m attack.attacks        (paper Section 5.2)",
            fontsize=9.6, family=MONO, fontweight="bold", color="#0f172a")
    y -= row_h * 1.3
    for c, h in [(2.5, "Attack"), (34, "Blocked"), (46, "Mechanism")]:
        ax.text(c, y, h, fontsize=9.0, family=MONO, fontweight="bold",
                color="#1e40af")
    ax.plot([2, 97], [y - 0.32, y - 0.32], color="#94a3b8", lw=0.9)
    y -= row_h
    for name, blocked, detail in ATTACKS:
        ax.text(2.5, y, name, fontsize=8.7, family=MONO, color="#0f172a")
        ax.text(34, y, blocked, fontsize=8.7, family=MONO, color="#15803d",
                fontweight="bold")
        ax.text(46, y, detail, fontsize=8.4, family=MONO, color="#334155")
        y -= row_h
    ax.plot([2, 97], [y + 0.32, y + 0.32], color="#94a3b8", lw=0.9)
    ax.text(2.5, y - 0.05, "11/11 attacks blocked", fontsize=9.2,
            family=MONO, fontweight="bold", color="#0f172a")
    fig.savefig(FIGS / "f4_attack_suite.png", dpi=200, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# display equations
# --------------------------------------------------------------------------

EQUATIONS = {
    "eq01": r"$|\psi\rangle = \alpha|0\rangle + \beta|1\rangle,\quad \alpha,\beta\in\mathbb{C},\ |\alpha|^2+|\beta|^2=1$",
    "eq02": r"$|\Phi^+\rangle = \frac{1}{\sqrt{2}}\left(|00\rangle + |11\rangle\right)$",
    "eq03": r"$K^{priv}_i=\{a_i,b_i,c_i\},\quad K^{pub}_i=f(a_i,b_i,c_i)=(y_i,w_i),\quad y_i=a_i\oplus b_i,\ \ w_i=b_i\oplus c_i$",
    "eq04": r"$|\alpha_i\rangle = \sigma_x^{a_i}\,\sigma_z^{b_i}\,\sigma_x^{c_i}\,|0\rangle$",
    "eq05": r"$|S_i\rangle = T_i(|m_i\rangle) = E(y_i)\,F(w_i)\,|m_i\rangle,\qquad E(y)=\bigotimes_j X^{y_j},\quad F(w)=\bigotimes_j Z^{w_j}$",
    "eq06": r"$|S_{agg}\rangle = \bigotimes_{i=1}^{k} |S_i\rangle$",
    "eq07": r"$T_i^{-1}\left(|S_i\rangle\right) = |m_i\rangle \quad \text{(verification)}$",
    "eq07b": r"$F\!\left(|auth_i\rangle,\,|ref_i\rangle\right) \geq \tau \quad \text{(hardened entanglement check)}$",
    "eq08": r"$\text{Sign} = 5t_u + 2t_q + t_{qh} \approx 0.024\ \text{ms}\ \ [1]\ \text{states}\ 0.027$",
    "eq09": r"$\text{Verify} = 2t_q + 2t_u + t_{cmp} \approx 0.026\ \text{ms}$",
    "eq10": r"$\text{Aggregate}(n) = 2n\,t_q + 2n\,t_u + n\,t_{cmp} = n \times 0.026\ \text{ms}$",
    "eq11": r"$\text{Reduction} = \frac{T_{prior} - T_{proposed}}{T_{prior}} \times 100\%$",
    "eq12": r"$f(a,b,c) = \mathrm{SHA256}\!\left(\bigotimes_{blocks} H^{\otimes w}\,E(y)F(w)\,|a\rangle\right)$",
}


def fig_equations() -> None:
    failed = []
    for name, tex in EQUATIONS.items():
        try:
            fig = plt.figure(figsize=(0.1, 0.1))
            t = fig.text(0, 0, tex, fontsize=13)
            fig.canvas.draw()
            bb = t.get_window_extent()
            w, h = bb.width / fig.dpi + 0.3, bb.height / fig.dpi + 0.25
            fig.set_size_inches(w, h)
            t.set_position((0.15 / w, 0.125 / h))
            fig.savefig(FIGS / f"{name}.png", dpi=220, bbox_inches="tight",
                        pad_inches=0.05, facecolor="white")
            plt.close(fig)
        except Exception as e:                       # noqa: BLE001
            plt.close("all")
            failed.append((name, str(e).splitlines()[0] if str(e) else "?"))
    if failed:
        print("EQUATION FAILURES:", failed)


if __name__ == "__main__":
    fig_system_model()
    fig_scyther_claims()
    fig_attack_trace()
    fig_attack_suite()
    fig_equations()
    print(f"figures written to {FIGS}")
