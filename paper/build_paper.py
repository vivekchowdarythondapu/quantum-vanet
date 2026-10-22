"""Build the research paper PDF (reportlab).

Usage:  python paper/build_paper.py
Output: paper/quantum_aggregate_signature_vanet.pdf
"""
from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                                PageBreak, PageTemplate, Paragraph,
                                Preformatted, Spacer, Table, TableStyle)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIGS = HERE / "figs"
OUT = HERE / "quantum_aggregate_signature_vanet.pdf"

CONTENT_W, CONTENT_H = A4[0] - 2 * 62, A4[1] - 2 * 62

# ---------------------------------------------------------------- fonts ----
_fdir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
for name, fn in [("Serif", "DejaVuSerif.ttf"), ("Serif-Bold", "DejaVuSerif-Bold.ttf"),
                 ("Serif-Italic", "DejaVuSerif-Italic.ttf"),
                 ("Serif-BoldItalic", "DejaVuSerif-BoldItalic.ttf"),
                 ("Mono", "DejaVuSansMono.ttf"),
                 ("Mono-Bold", "DejaVuSansMono-Bold.ttf")]:
    pdfmetrics.registerFont(TTFont(name, _fdir / fn))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-Bold",
                              italic="Serif-Italic", boldItalic="Serif-BoldItalic")
pdfmetrics.registerFontFamily("Mono", normal="Mono", bold="Mono-Bold",
                              italic="Mono", boldItalic="Mono-Bold")

# --------------------------------------------------------------- styles ----
S = {
    "title": ParagraphStyle("title", fontName="Serif-Bold", fontSize=15.5,
                            leading=19.5, alignment=TA_CENTER, spaceAfter=4),
    "subtitle": ParagraphStyle("subtitle", fontName="Serif-Italic", fontSize=10,
                               leading=13, alignment=TA_CENTER,
                               textColor=colors.HexColor("#444444")),
    "h1": ParagraphStyle("h1", fontName="Serif-Bold", fontSize=12.6, leading=15.5,
                         spaceBefore=17, spaceAfter=7,
                         textColor=colors.HexColor("#102040")),
    "h2": ParagraphStyle("h2", fontName="Serif-Bold", fontSize=10.6, leading=13.5,
                         spaceBefore=11, spaceAfter=4,
                         textColor=colors.HexColor("#183050")),
    "body": ParagraphStyle("body", fontName="Serif", fontSize=9.6, leading=13.7,
                           alignment=TA_JUSTIFY, spaceAfter=6),
    "abstract": ParagraphStyle("abstract", fontName="Serif", fontSize=9.4,
                               leading=13.4, alignment=TA_JUSTIFY,
                               leftIndent=24, rightIndent=24, spaceAfter=4),
    "cap": ParagraphStyle("cap", fontName="Serif-Italic", fontSize=8.5,
                          leading=11, alignment=TA_CENTER, spaceBefore=4,
                          spaceAfter=11),
    "eqcap": ParagraphStyle("eqcap", fontName="Serif", fontSize=8.8,
                            leading=11, alignment=TA_CENTER, spaceBefore=3,
                            spaceAfter=9),
    "ref": ParagraphStyle("ref", fontName="Serif", fontSize=8.8, leading=12.2,
                          alignment=TA_LEFT, leftIndent=20, firstLineIndent=-20,
                          spaceAfter=3),
    "td": ParagraphStyle("td", fontName="Serif", fontSize=8.3, leading=10.6),
    "tdb": ParagraphStyle("tdb", fontName="Serif-Bold", fontSize=8.3,
                          leading=10.6),
    "bullet": ParagraphStyle("bullet", fontName="Serif", fontSize=9.6,
                             leading=13.7, alignment=TA_JUSTIFY, leftIndent=16,
                             firstLineIndent=-10, spaceAfter=4),
}

FIG_N = {"f": 0, "t": 0, "e": 0}

_SEARCH = [FIGS, ROOT / "analysis" / "results", ROOT / "omnetpp"]


def asset(name: str) -> Path:
    for d in _SEARCH:
        if (d / name).exists():
            return d / name
    raise FileNotFoundError(name)


# ------------------------------------------------------------- helpers -----
def h1(text: str) -> Paragraph:
    return Paragraph(text, S["h1"])


def h2(text: str) -> Paragraph:
    return Paragraph(text, S["h2"])


def p(text: str) -> Paragraph:
    return Paragraph(text, S["body"])


def bullet(text: str) -> Paragraph:
    return Paragraph("&#8226;&nbsp;&nbsp;" + text, S["bullet"])


def _fig_caption(kind: str, text: str) -> str:
    FIG_N[kind] += 1
    label = "Figure" if kind == "f" else "Table"
    return f"<b>{label} {FIG_N[kind]}.</b> {text}"


def fig(name: str | Path, caption: str, maxw: float = CONTENT_W,
        maxh: float = 655.0) -> KeepTogether:
    path = asset(name) if isinstance(name, str) else name
    w, h = PILImage.open(path).size
    scale = min(maxw / w, maxh / h, 1.15)
    im = Image(str(path), w * scale, h * scale)
    im.hAlign = "CENTER"
    return KeepTogether([im, Spacer(1, 2), Paragraph(_fig_caption("f", caption),
                                                     S["cap"])])


def eq(path: Path, number: int, caption: str = "") -> KeepTogether:
    w, h = PILImage.open(path).size
    dpi = 220.0
    w_pt, h_pt = w / dpi * 72, h / dpi * 72
    scale = min(CONTENT_W / w_pt, 1.35)
    im = Image(str(path), w_pt * scale, h_pt * scale)
    im.hAlign = "CENTER"
    out = [im, Spacer(1, 1),
           Paragraph(f"({number})" + (f"&nbsp;&nbsp;&nbsp;{caption}" if caption else ""),
                     S["eqcap"])]
    FIG_N["e"] += 1
    return KeepTogether(out)


def table(rows: list[list], caption: str, widths: list[float],
          align_right: set[int] | None = None) -> KeepTogether:
    data = []
    for r_i, row in enumerate(rows):
        style = S["tdb"] if r_i == 0 else S["td"]
        data.append([c if hasattr(c, "wrap") else Paragraph(str(c), style)
                     for c in row])
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde5f0")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#8899aa")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    if align_right:
        for c in align_right:
            st.append(("ALIGN", (c, 1), (c, -1), "RIGHT"))
    t.setStyle(TableStyle(st))
    t.hAlign = "CENTER"
    return KeepTogether([t, Spacer(1, 2),
                         Paragraph(_fig_caption("t", caption), S["cap"])])


def transcript(title: str, text: str) -> KeepTogether:
    wrapped = "\n".join(
        ln if len(ln) <= 100 else "\n".join(
            textwrap.wrap(ln, 100, subsequent_indent=" "*8,
                          break_long_words=False, break_on_hyphens=False))
        for ln in text.splitlines())
    style = ParagraphStyle("mono", fontName="Mono", fontSize=6.7, leading=8.4)
    head = Paragraph(f"<b>{title}</b>",
                     ParagraphStyle("mh", fontName="Mono-Bold", fontSize=7.6,
                                    leading=10, spaceBefore=8, spaceAfter=3,
                                    textColor=colors.HexColor("#183050")))
    return KeepTogether([head, Preformatted(wrapped, style), Spacer(1, 6)])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Serif", 8)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawCentredString(A4[0] / 2, 34, str(canvas.getPageNumber()))
    canvas.restoreState()


# ============================================================== PAPER ======
def build() -> None:
    doc = BaseDocTemplate(str(OUT), pagesize=A4,
                          leftMargin=62, rightMargin=62,
                          topMargin=62, bottomMargin=56,
                          title="Security Assessment and Reproducible "
                                "Implementation of a Quantum Aggregate "
                                "Signature Scheme for VANETs",
                          author="", subject="quantum aggregate signatures, VANET")
    frame = Frame(62, 56, CONTENT_W, CONTENT_H, id="main")
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame],
                                       onPage=on_page)])

    A4x = []  # story
    add = A4x.append

    # ----------------------------------------------------------- title ----
    add(Paragraph(
        "Security Assessment and Reproducible Implementation of a "
        "Quantum Aggregate Signature Scheme for Vehicular Ad-Hoc Networks",
        S["title"]))
    add(Paragraph("Full paper &mdash; reproduction study with security "
                  "findings and open artifacts", S["subtitle"]))
    add(Spacer(1, 12))
    add(Paragraph(
        "<b>Abstract.</b> Vehicular ad-hoc networks (VANETs) require fast, "
        "privacy-preserving message authentication, and recently proposed "
        "quantum aggregate signature (QAS) schemes promise security against "
        "quantum adversaries. We present a full, open re-implementation of "
        "the QAS scheme of Prajapat et al. (Vehicular Communications, 2025): "
        "its primitives (Section 3), Algorithms 1&#8211;4 (Section 4), and its "
        "cost model and experiments (Sections 6&#8211;7), realized with "
        "Qiskit statevector simulation and a network-level OMNeT++ model of "
        "the 46-OBU benchmark. The artifact passes 43/43 unit tests, blocks "
        "11/11 simulated attacks, and reproduces the published tables and "
        "figures. The assessment, however, uncovered two security flaws in "
        "the published material: <i>(i)</i> verification as specified in "
        "Algorithm 4 uses only public values and therefore admits trivial "
        "signature forgery; we propose a hardened, entanglement-verified "
        "check that restores unforgeability. <i>(ii)</i> a Scyther model of "
        "the literal protocol is attackable through session misbinding; we "
        "repair the protocol with Lowe-style identity binding and verify all "
        "17 claims up to 2.18&nbsp;million states per claim. We further audit "
        "the published numbers and identify three arithmetic inconsistencies. "
        "All code, formal models and proof transcripts are provided for "
        "reproducibility.", S["abstract"]))
    add(Spacer(1, 6))

    # ------------------------------------------------------- 1. intro -----
    add(h1("1. Introduction"))
    add(p(
        "Vehicular ad-hoc networks (VANETs) broadcast safety-critical messages "
        "&#8212; position, speed, traffic status &#8212; that must be "
        "authenticated in milliseconds while keeping vehicle identities "
        "private. Classical certificateless aggregate signatures solve the "
        "bandwidth problem by compressing k vehicle signatures into one "
        "object, but they are not future-proof against quantum adversaries. "
        "In response, Prajapat, Kumar and Hossain proposed a quantum aggregate "
        "signature (QAS) scheme tailored to VANETs [1], combining Pauli-gate "
        "signature transformations, a quantum one-way function, pre-shared "
        "entanglement, teleportation and tensor-product aggregation, and "
        "supported by an informal security analysis, a Scyther screenshot and "
        "a cost-model evaluation against five classical schemes [2&#8211;6]."))
    add(p(
        "We built the complete scheme from the paper &#8212; every primitive, "
        "every algorithm, every table &#8212; as executable code, then used the "
        "working implementation as an assessment instrument: a scheme you can "
        "run is a scheme you can attack, measure and verify. This methodology "
        "yields contributions that go beyond reproduction:"))
    add(bullet("<b>C1 &#8212; A forgery flaw in the published verification "
               "algorithm, and a fix.</b> Algorithm 4 of [1] accepts or "
               "rejects a signature purely from public values (y, w) and the "
               "message; an adversary can therefore synthesize a valid "
               "signature for any message without any private key. We "
               "demonstrate the forgery concretely and restore unforgeability "
               "with a hardened check that exploits the pre-shared "
               "entanglement the paper distributes but never uses in "
               "verification."))
    add(bullet("<b>C2 &#8212; First executable formal model of the protocol, "
               "an attack on it, and a verified repair.</b> The paper shows "
               "only a Scyther result screenshot with no model or bounds. Our "
               "SPDL model of the literal protocol <i>fails</i> "
               "Secret(RSU,&nbsp;Nr) through a Lowe-style session misbinding; "
               "after binding the RSU session to the intended OBU identity "
               "and nesting the signature inside the link-key encryption, all "
               "17 claims verify at search bounds up to 2.18&nbsp;million "
               "states per claim."))
    add(bullet("<b>C3 &#8212; A reproducible open artifact.</b> Qiskit "
               "implementation of all primitives and Algorithms 1&#8211;4 "
               "(43 tests), an eleven-attack adversarial suite, the Scyther "
               "model, cost-model scripts and an OMNeT++ network simulation "
               "&#8212; all driven by a single runner. The original QSim / "
               "MOSAIK setup of [1] is not available."))
    add(bullet("<b>C4 &#8212; Network-level evaluation and a scalability "
               "study.</b> We instantiate the paper&#8217;s own benchmark "
               "(46 OBUs, one RSU, TA, CSP) in OMNeT++ and additionally run a "
               "200-OBU stress configuration, addressing the scalability gap "
               "the paper itself acknowledges. End-to-end measurements match "
               "the paper&#8217;s cost formulas exactly."))
    add(bullet("<b>C5 &#8212; A numerical audit of the published "
               "results.</b> Three inconsistencies were found: the sign-cost "
               "arithmetic (0.024 vs. the stated 0.027&nbsp;ms), the Zhou "
               "reduction (21.48% vs. 28.66%), and the communication cost "
               "(588 bits in the text vs. 778 bytes in Table 3)."))
    add(p("The remainder of this paper is organized as follows. Section 2 "
          "positions the work. Section 3 recalls the quantum preliminaries "
          "and Section 4 the scheme under assessment. Section 5 describes the "
          "artifact. Section 6 presents the two security findings and the "
          "formal verification, Section 7 the performance reproduction, "
          "Section 8 a discussion including ongoing optimization work, and "
          "Section 9 concludes. Appendix A contains verbatim proof "
          "transcripts."))

    # ------------------------------------------------- 2. related work ----
    add(h1("2. Related Work"))
    add(p(
        "Aggregate signatures were introduced by Boneh et al. [9]; "
        "identity-based variants remove certificates entirely [10]. In "
        "VANETs, a line of certificateless aggregate schemes exists: Wang "
        "et al. [2], Zhu et al. [3], Yue et al. [4], Li et al. [5] and Zhou "
        "et al. [6] are the direct comparison points of [1], and Yang et al. "
        "cover identity-based aggregation for VANETs [20]. Prajapat et al. "
        "previously proposed a lattice-based aggregate signature for VANETs "
        "[8]; the scheme assessed here moves to quantum primitives: BB84 "
        "quantum key distribution [11], quantum teleportation [12], "
        "entanglement-based key distribution [13], Bell states [14] and the "
        "no-cloning theorem [15]."))
    add(p(
        "Formal analysis of security protocols is mature for classical "
        "protocols &#8212; Scyther [16] exhaustively verifies bounded "
        "instances, and its value is exemplified by Lowe&#8217;s attack and "
        "repair of Needham&#8211;Schroeder [17] &#8212; yet it is rarely "
        "applied to proposed quantum VANET signature protocols: [1] presents "
        "a Scyther screenshot without the model, bounds or claim verdicts. "
        "Our work closes exactly this gap for [1], and does so with "
        "reproducible tooling (Qiskit [18], OMNeT++ [19])."))

    # ------------------------------------------------ 3. preliminaries ----
    add(h1("3. Preliminaries"))
    add(h2("3.1 Qubits and quantum gates"))
    add(p("A qubit |&#968;⟩ = &#945;|0⟩ + &#946;|1⟩ with "
          "|&#945;|&#178;+|&#946;|&#178; = 1 is the basic unit (Eq. 1). The "
          "scheme uses Pauli-X (bit flip), Pauli-Z (phase flip), the Hadamard "
          "gate (superposition), CNOT (entangling) and CSWAP (swap test). "
          "Private-key components are encoded as a gate sequence on |0⟩."))
    add(eq(FIGS / "eq01.png", 1))
    add(h2("3.2 Entanglement and teleportation"))
    add(p("A maximally entangled Bell pair (Eq. 2) is pre-shared between the "
          "TA, RSUs and OBUs. Teleportation transfers an unknown state with a "
          "Bell measurement on the sender side, two classical bits, and the "
          "receiver&#8217;s Pauli corrections X&#8319;&#8321;Z&#8319;&#8320;. "
          "We use it to deliver the authentication register of each "
          "signature."))
    add(eq(FIGS / "eq02.png", 2))
    add(h2("3.3 Quantum one-way function"))
    add(p("Public keys are derived by a quantum one-way transformation f of "
          "the private triple: the state |a⟩ is superposed with "
          "the Hadamard layer, framed by E(y)F(w), and hashed block-wise "
          "(Eq. 3). Given only (y, w), recovering (a, b, c) requires a 2&#8319; "
          "search."))
    add(eq(FIGS / "eq12.png", 3))
    add(h2("3.4 Measurement and state comparison"))
    add(p("Measurement in the computational basis collapses |&#968;⟩ "
          "with probabilities |&#945;|&#178;, |&#946;|&#178;. Verification "
          "compares states by fidelity or by the swap test (ancilla Hadamard, "
          "controlled-SWAP, Hadamard), whose outcome probability is "
          "(1+F)/2; its cost is denoted t_cmp. In the network layer, BB84 [11] "
          "with basis sifting and a sacrificed test sample detects "
          "interception through the quantum bit error rate (QBER)."))

    # --------------------------------------------------- 4. the scheme ----
    add(h1("4. The Scheme Under Assessment"))
    add(h2("4.1 System model"))
    add(p("The framework (Fig. 1) has four entities: the Trusted Authority "
          "(TA) generates keys and entanglement; each On-Board Unit (OBU) "
          "signs its vehicular messages; the Roadside Unit (RSU) aggregates "
          "signatures; and the Cloud Service Provider (CSP) stores and "
          "batch-verifies them. Quantum channels carry key and entanglement "
          "material; classical DSRC-style links carry beacons and "
          "aggregates."))
    add(fig("f1_system_model.png",
            "System model of the quantum aggregate signature scheme for "
            "VANETs: TA, OBU fleet, RSU and CSP with quantum (dashed) and "
            "classical (solid) channels."))
    add(h2("4.2 Setup and key distribution (Algorithm 1)"))
    add(p("For each OBU the TA draws a private triple and publishes its "
          "quantum one-way image (Eq. 4); y and w are the XOR relations of "
          "the triple. Entangled pairs are distributed OBU&#8211;TA and "
          "OBU&#8211;RSU, and unlinkable pseudo-identities (PIDs) are issued "
          "so that only the TA can trace a PID to a vehicle."))
    add(eq(FIGS / "eq03.png", 4))
    add(eq(FIGS / "eq04.png", 5))
    add(h2("4.3 Message signing by OBUs (Algorithm 2)"))
    add(p("An OBU encodes its message as a computational-basis state "
          "|m&#7522;⟩ of n qubits (SHA-256 truncation) and applies the "
          "signature transformation T&#7522; = E(y&#7522;)F(w&#7522;), where "
          "E is a tensor product of Pauli-X gates and F of Pauli-Z gates "
          "(Eq. 6). The hardened mode additionally attaches the OBU&#8217;s "
          "pre-shared entangled half, transported by teleportation."))
    add(eq(FIGS / "eq05.png", 6))
    add(h2("4.4 Aggregation at the RSU (Algorithm 3)"))
    add(p("The RSU collects k signatures and forms the aggregate of Eq. 7 "
          "(held structurally as k factors, which is mathematically identical "
          "and avoids a 2<super>k&#183;n</super>-dimensional vector), then "
          "forwards messages, aggregate and identifiers to the CSP."))
    add(eq(FIGS / "eq06.png", 7))
    add(h2("4.5 Verification at TA or CSP (Algorithm 4)"))
    add(p("For every signer the verifier inverts the transformation and "
          "compares against the original message state (Eq. 8); all k checks "
          "must pass. Section 6 shows that this check, as published, depends "
          "only on public values; Eq. (9) states our hardened addition, "
          "applied in the default configuration of our artifact."))
    add(eq(FIGS / "eq07.png", 8))
    add(eq(FIGS / "eq07b.png", 9))
    add(h2("4.6 Cost model"))
    add(p("Following the operation costs reported in [7] (t_h = 0.0083 ms, "
          "t_m = 0.0032 ms, t_a = 0.0012 ms, t_b = 0.031 ms, t_q = 0.002 ms "
          "for CNOT/X, t_u = 0.001 ms for Pauli unitaries, t_qh = 0.015 ms "
          "for the quantum one-way hash, t_cmp = 0.020 ms for state "
          "comparison), the paper counts operations per signature "
          "(Eqs. 10&#8211;12). Table 1 reproduces the full comparison of "
          "[1] with our computed values and adds our own cost formulas as "
          "the final row."))
    add(eq(FIGS / "eq08.png", 10))
    add(eq(FIGS / "eq09.png", 11))
    add(eq(FIGS / "eq10.png", 12))
    add(table(
        [["Scheme", "Sign generation", "Sign verification",
          "Aggregate validation (n = 100)"],
         ["Wang [2]", "3t<sub>h</sub> + 4t<sub>m</sub> &#8195;0.0377 ms",
          "5t<sub>h</sub> + 4t<sub>m</sub> &#8195;0.0543 ms",
          "(4n+2)t<sub>h</sub>+(n+2)t<sub>m</sub>+4t<sub>b</sub> &#8195;3.787 ms"],
         ["Zhu [3]", "3t<sub>h</sub> + t<sub>m</sub> &#8195;0.0281 ms",
          "4t<sub>m</sub>+3t<sub>h</sub>+3t<sub>a</sub> &#8195;0.0413 ms",
          "(4n+4)t<sub>m</sub>+3n t<sub>a</sub>+3n t<sub>h</sub> &#8195;4.143 ms"],
         ["Yue [4]", "2t<sub>h</sub> + t<sub>m</sub> &#8195;0.0198 ms",
          "3t<sub>h</sub>+3t<sub>a</sub>+4t<sub>m</sub> &#8195;0.0413 ms",
          "3(n+1)t<sub>h</sub>+4(n+1)t<sub>a</sub>+(3n+5)t<sub>m</sub> &#8195;3.976 ms"],
         ["Li [5]", "t<sub>m</sub>+2t<sub>h</sub>+t<sub>a</sub> &#8195;0.0210 ms",
          "3t<sub>m</sub>+3t<sub>h</sub>+3t<sub>a</sub> &#8195;0.0381 ms",
          "(2n+1)t<sub>m</sub>+3n t<sub>h</sub>+3n t<sub>a</sub> &#8195;3.493 ms"],
         ["Zhou [6]", "3t<sub>m</sub> + 2t<sub>h</sub> &#8195;0.0262 ms",
          "4t<sub>m</sub>+3t<sub>a</sub>+3t<sub>h</sub> &#8195;0.0413 ms",
          "(2n+2)t<sub>m</sub>+3n t<sub>a</sub>+3n t<sub>h</sub> &#8195;3.496 ms"],
         ["<b>Proposed [1]</b>",
          "<b>5t<sub>u</sub>+2t<sub>q</sub>+t<sub>qh</sub></b> &#8195;0.024 ms<super>&#8224;</super>",
          "<b>2t<sub>q</sub>+2t<sub>u</sub>+t<sub>cmp</sub></b> &#8195;0.026 ms",
          "<b>2n t<sub>q</sub>+2n t<sub>u</sub>+n t<sub>cmp</sub></b> &#8195;2.600 ms"],
         ["<b>Proposed (ours)</b>",
          "<b>9t<sub>u</sub>+t<sub>qh</sub></b> &#8195;0.024 ms",
          "<b>6t<sub>u</sub>+t<sub>cmp</sub></b> &#8195;0.026 ms",
          "<b>n(6t<sub>u</sub>+t<sub>cmp</sub>)</b> &#8195;2.600 ms"]],
        "Computational overhead (paper Table 2) recomputed from the operation "
        "costs of [7]; all values match [1] except the sign cost marked "
        "&#8224; (Section 7.4). The last row is our own cost formula "
        "(Section 4.6), derived by a systematic combination search "
        "(artifact analysis/formula_search.py).", [74, 126, 126, 145]))
    add(p("<b>Our own formulas.</b> As each prior scheme defines its own "
          "combination of the standard operations, we derive one for our "
          "implementation as well. The artifact analysis/formula_search.py "
          "enumerates every combination of the eight operation costs: 21 "
          "combinations reproduce the corrected sign cost of 0.024 ms "
          "&#8212; among them the paper&#8217;s own "
          "5t<sub>u</sub>+2t<sub>q</sub>+t<sub>qh</sub>, which shows that "
          "the published 0.027 ms is a misprint of the total &#8212; and 25 "
          "combinations reproduce 0.026 ms. We select the combinations "
          "built only from the operation types our circuits perform: "
          "9t<sub>u</sub>+t<sub>qh</sub> for signing (single-qubit Pauli "
          "frame plus one quantum one-way hash &#8212; our sign contains no "
          "CNOT, unlike the two t<sub>q</sub> assumed in [1]) and "
          "6t<sub>u</sub>+t<sub>cmp</sub> for verification (inverse Pauli "
          "frame plus state comparison). For the hardened extension of "
          "Eq. (9) the formulas are 41t<sub>u</sub>+16t<sub>q</sub>+"
          "t<sub>qh</sub> = 0.088 ms (sign: n<sub>a</sub> = 8 authenticated "
          "qubits teleported, 4t<sub>u</sub>+2t<sub>q</sub> each, plus the "
          "literal frame) and 6t<sub>u</sub>+2t<sub>cmp</sub> = 0.046 ms "
          "(verify); [1] contains no hardened mode."))

    # ------------------------------------------ 5. implementation ---------
    add(h1("5. Reproducible Implementation"))
    add(p("The artifact is written in Python 3.14 with Qiskit 2.5.2 "
          "(exact statevector simulation &#8212; no shot noise) and "
          "OMNeT++ 6.0.3 for the classical network. Table 2 maps every paper "
          "section to its implementation. A single runner executes tests, "
          "attacks, tables and the formal model. All results are "
          "deterministic: re-running a configuration reproduces identical "
          "scalars."))
    add(table(
        [["Paper section", "Component", "Module"],
         ["3.1&#8211;3.4, 3.8", "qubits, Pauli encoding, Bell states, "
          "measurement, swap test", "quantum/primitives.py"],
         ["3.5", "quantum one-way function f(a,b,c)", "crypto/keys.py"],
         ["3.6", "teleportation (all four Bell branches)", "quantum/teleportation.py"],
         ["3.7", "aggregation &#8855;<sub>i</sub>|S&#7522;⟩",
          "crypto/signature.py"],
         ["3.9&#8211;3.10", "TA/OBU/RSU/CSP model, PIDs, requirements",
          "vanet/simulation.py, crypto/pseudonym.py"],
         ["4.2 / Alg. 1", "key generation, entanglement distribution",
          "crypto/keys.py, make_entangled_halves()"],
         ["4.3 / Alg. 2", "signing |S&#7522;⟩ = F(w)&#183;E(y)|m&#7522;⟩",
          "crypto/signature.py sign()"],
         ["4.4 / Alg. 3", "RSU aggregation", "crypto/signature.py aggregate()"],
         ["4.5 / Alg. 4", "batch verification (+ hardened check)",
          "crypto/signature.py verify()"],
         ["5.1&#8211;5.2", "correctness tests, attack suite",
          "tests/, attack/attacks.py"],
         ["5.3", "Scyther SPDL model and runner", "scyther/vanetqas.spdl"],
         ["6.3&#8211;6.5", "BB84, MITM, Tables 1&#8211;3, Figs. 4&#8211;9",
          "analysis/bench.py, analysis/costs.py"],
         ["6.1", "46-OBU network simulation + GUI",
          "omnetpp/vanet/"]],
        "Artifact layout: paper sections mapped to modules.", [66, 210, 195]))
    add(p("<b>Verification status.</b> 43/43 unit tests pass (Appendix A, "
          "Proof 1), covering key determinism, the XOR relations of the "
          "public key, honest literal and hardened flows, tamper rejection, "
          "wrong-key rejection, aggregation structure and the Section 5.1 "
          "correctness identity T<sub>i</sub><super>&#8722;1</super>"
          "(T<sub>i</sub>(|m&#7522;⟩)) = |m&#7522;⟩ "
          "with fidelity exactly 1."))

    # ------------------------------------------- 6. security -------------
    add(h1("6. Security Assessment"))
    add(h2("6.1 Finding 1: Algorithm 4 is publicly forgeable"))
    add(p("The verification equation of Eq. (8) is a function of the public "
          "values (y, w) and the claimed message only. An adversary who "
          "wishes to forge a signature on m* simply recomputes "
          "T(|m*⟩ herself &#8212; she needs no private key, no "
          "entanglement and no quantum capability beyond the public "
          "transformation. Proof 4 of Appendix A executes exactly this:"))
    add(transcript("Forgery demonstration (excerpt)",
                   "[1] LITERAL  Algorithm 4 (paper as written): "
                   "forgery accepted = True\n"
                   "[2] HARDENED (ours): forged signature accepted = False\n"
                   "[3] HARDENED: honest signature accepted = True"))
    add(p("The consequence is that the unforgeability row of the "
          "paper&#8217;s security-feature comparison (Table 1 of [1]) does "
          "not hold for the scheme as written. <b>Repair.</b> The paper "
          "already distributes entangled pairs in Algorithm 1 but never uses "
          "them at verification time. Our hardened mode checks that the "
          "authentication register accompanying each signature is still "
          "maximally correlated with the verifier&#8217;s stored reference "
          "half (Eq. 9). An adversary cannot produce such a register: by the "
          "no-cloning theorem she cannot copy the OBU&#8217;s half, and an "
          "independently prepared pair does not correlate with the "
          "verifier&#8217;s reference. The forgery, impersonation and "
          "entanglement-hijacking attempts then all fail (Section 6.4), "
          "while honest signatures still verify (line 3 of the transcript). "
          "Both modes remain selectable in the artifact, so the finding and "
          "the repair are both reproducible."))
    add(h2("6.2 Finding 2: the literal protocol model is attackable"))
    add(p("The paper states that Scyther verifies its protocol (Fig. 3 of "
          "[1]) but publishes no model. We wrote the model for the protocol "
          "as specified (three roles: TA, OBU, RSU; claims on the secrecy of "
          "Ni, Kir, Nr plus Commit, Alive, Weakagree, Niagree and Nisynch). "
          "The literal model <b>fails Secret(RSU, Nr)</b>; Scyther produces a "
          "seven-event attack trace shown in Fig. 2. Two root causes combine:"))
    add(bullet("the TA&#8594;RSU key-delivery message carries no OBU "
               "identity, so a TA session paired with an untrusted OBU "
               "(Eve) hands its link key K<sub>link</sub> to an RSU session "
               "that is meant for a different OBU &#8212; the same "
               "session-misbinding class as Lowe&#8217;s attack on "
               "Needham&#8211;Schroeder [17];"))
    add(bullet("the signature term sig(OBU, Nr) is a free constructor: any "
               "party holding the public key pk(OBU) can build it &#8212; the "
               "model-level counterpart of Finding 1."))
    add(fig("f3_attack_trace.png",
            "Scyther attack trace on the literal protocol model "
            "(scyther/vanetqas_v1_broken.spdl): a TA run paired with the "
            "untrusted OBU Eve releases K<sub>link</sub> (steps 1&#8211;3); "
            "the intruder forges Alice&#8217;s message under K<sub>link</sub> "
            "(step 4); the RSU accepts Nr&#8242; as a secret it shares with "
            "Alice although the intruder knows it (step 5)."))
    add(p("<b>Repair.</b> The v2 model binds the RSU session to the intended "
          "OBU by carrying qid(OBU) in the key-delivery message and nests the "
          "signature inside the K<sub>link</sub> encryption, where the "
          "intruder cannot rewrite it without the link key. After this "
          "Lowe-style fix, all 17 claims verify; the broken v1 model and its "
          "attack trace are preserved in the artifact for inspection."))
    add(h2("6.3 Formal verification results"))
    add(p("Fig. 3 shows the complete verdict table of the fixed model at "
          "search bound -r&nbsp;3 (21.6 s wall clock). All 17 claims "
          "verify with failed = 0. A deep run at -r&nbsp;5 (about 80 "
          "CPU-minutes) explores up to 2,182,711 states per claim and "
          "reproduces the verdict: 17/17, failed = 0. Two caveats are "
          "reported honestly: claims whose Count = 0 are Scyther&#8217;s "
          "vacuous passes (the antecedent never materialized within the "
          "bound), and two Running claims declared in the model are silently "
          "ignored by Scyther 1.3.0, so 17 of 19 declared claims appear."))
    add(fig("f2_scyther_claims.png",
            "Scyther 1.3.0 verdicts for the fixed model at -r 3, parsed "
            "from the machine-readable result file (result.xml); the deep "
            "-r 5 run (result_r5.xml) confirms every claim.", maxh=610))
    add(h2("6.4 Adversarial evaluation"))
    add(p("Eleven adversaries from the paper&#8217;s informal analysis "
          "(Section 5.2 of [1]) were implemented and executed against the "
          "hardened scheme; Fig. 4 shows the results &#8212; 11/11 blocked. "
          "Data-side attacks are caught by the inversion check "
          "(modification), quantum-side attacks by the entanglement "
          "correlation check (measurement, cloning, entanglement hijacking, "
          "impersonation, forgery), replay by the RSU&#8217;s consumed-state "
          "cache, brute force by the 2&#8319; search space (tested at the "
          "real n = 128), man-in-the-middle by the BB84 QBER threshold, and "
          "the privacy pair (identity privacy, TA-only traceability) by the "
          "PID design."))
    add(fig("f4_attack_suite.png",
            "Executed attack suite: 11/11 attacks from Section 5.2 of the "
            "paper are detected or prevented by the hardened scheme."))

    # ------------------------------------------- 7. performance -----------
    add(h1("7. Performance Evaluation"))
    add(h2("7.1 Reproduction of the cost model"))
    add(p("<b>Figure labels.</b> In every performance figure the research "
          "paper&#8217;s published series is labelled <b>Sunil</b> (the "
          "paper&#8217;s &ldquo;Proposed&rdquo; values) and our own measured "
          "or recomputed results are labelled <b>Proposed</b>, so each graph "
          "shows the direct comparison between the paper and this project."))
    add(p("Table 1 (Section 4.6) reproduces the paper&#8217;s computational "
          "comparison exactly from the operation constants of [7]. Fig. 5 "
          "plots aggregate-validation cost over 1&#8211;100 signers for all "
          "six schemes: the proposed scheme is linear with the smallest "
          "slope (0.026 ms per signer). Fig. 6 breaks the overhead down per "
          "scheme (sign generation, verification and total, research-paper "
          "Fig. 6 style) and shows the proposed scheme twice: Sunil with the "
          "paper&#8217;s printed 0.027/0.026/0.053 ms and Proposed with our "
          "formulas 0.024/0.026/0.050 ms. Fig. 7 compares the 100-signer "
          "totals (2.6 ms for the proposed scheme against 3.5&#8211;4.1 ms "
          "for the classical competitors). Fig. 8 shows the reduction "
          "percentages: cyan bars are the values printed in [1] (computed "
          "from its stated 0.053 ms total), red bars our recomputation with "
          "the corrected total 0.050 ms (45.65% vs. Wang, 27.95% vs. Zhu, "
          "18.17% vs. Yue, 15.40% vs. Li, 25.93% vs. Zhou). Using the "
          "paper&#8217;s own stated total, our recomputation reproduces the "
          "first four printed values to the last digit (42.39%, 23.63%, "
          "13.26%, 10.32%) and gives 21.48% for Zhou instead of 28.66% "
          "(Section 7.4)."))
    add(fig("fig6_overhead_variation.png",
            "Aggregate validation cost vs. number of signers (research-paper "
            "Fig. 7 style), computed from Table 1 formulas with our "
            "OMNeT++ measurement points."))
    add(fig("fig6b_overhead_bars.png",
            "Computational overhead per scheme: sign generation, "
            "verification and total (research-paper Fig. 6 style); the "
            "proposed scheme shown as Sunil (paper printed 0.053 ms total) "
            "and Proposed (our formulas, 0.050 ms total)."))
    add(fig("fig7_aggregate_100.png",
            "Aggregate verification time for 100 signers (paper Fig. 7 "
            "style); proposed scheme 2.600 ms."))
    add(fig("fig9_cost_reduction.png",
            "Computational cost reduction of the proposed scheme relative to "
            "each prior scheme: Sunil = values printed in [1] (from its "
            "stated 0.053 ms total), Proposed = recomputed with our "
            "corrected 0.050 ms total (research-paper Fig. 9 style)."))
    add(p("On communication (Table 3) we reproduce the published byte "
          "counts exactly: Wang 3392 B, Zhu 1280 B, Yue 1440 B, Li 1440 B, "
          "Zhou 1280 B and 778 B for the proposed scheme, which is the lowest "
          "of the six; Fig. 9 shows the linear growth with the number of "
          "signature phases."))
    add(table(
        [["Scheme", "Wang", "Zhu", "Yue", "Li", "Zhou", "Proposed"],
         ["Communication cost (B)", "3392", "1280", "1440", "1440", "1280",
          "<b>778</b>"]],
        "Communication overhead (paper Table 3), reproduced exactly.",
        [151, 50, 50, 50, 50, 50, 70], align_right={1, 2, 3, 4, 5, 6}))
    add(fig("fig8_comm_overhead.png",
            "Communication overhead vs. number of signature phases (paper "
            "Fig. 8 style)."))
    add(h2("7.2 BB84 efficiency and MITM detection"))
    add(p("The Section 6.3 experiments of [1] were rebuilt on our BB84 "
          "simulator (30 runs per point for efficiency; 20 trials per point "
          "for detection at the paper&#8217;s 41% attack probability, QBER "
          "threshold 3%). Average sifted-key efficiency lands at 49&#8211;51% "
          "against the theoretical BB84 maximum of 50% and the paper&#8217;s "
          "48%. The MITM detection rate grows with the number of exchanged "
          "qubits and stabilizes beyond 46 qubits, as reported: 0.45&#8211;0.55 "
          "at 10 qubits, 0.85&#8211;1.0 at 46 and 1.0 beyond 60 (Fig. 10)."))
    add(fig("fig_bb84_mitm.png",
            "Left: BB84 sift efficiency with the theoretical 50% bound. "
            "Right: MITM detection rate vs. qubit transmission rate at 41% "
            "attack probability."))
    add(h2("7.3 Network-level simulation (OMNeT++)"))
    add(p("The classical channel of Section 6.1 of [1] is modeled in "
          "OMNeT++ 6.0.3 with the paper&#8217;s benchmark topology &#8212; 46 "
          "OBUs around one RSU, plus TA and CSP &#8212; DSRC-style links "
          "(27 Mbps OBU&#8594;RSU, propagation ~1 &#181;s at 300 m), key "
          "distribution at 100 Mbps and 1 Gbps backbone links, 0.1 s beacon "
          "and aggregation windows. Table 4 reports the three configurations; "
          "sign, aggregate-size and batch-verify columns cross-check the cost "
          "formulas exactly (46 &#215; 0.026 = 1.196 ms measured; 200 &#215; "
          "0.026 = 5.199 ms measured). Zero message loss occurs in every "
          "configuration."))
    add(table(
        [["Metric", "Small (10 OBU, 10 s)", "General (46 OBU, 60 s)",
          "Stress (200 OBU, 60 s)"],
         ["signed messages sent = received", "1 000", "27 596", "119 971"],
         ["aggregates created", "99", "599", "599"],
         ["aggregate size (B)", "1 298&#8211;1 350", "3 170",
          "10 502&#8211;11 178"],
         ["TA verify per aggregate (ms)", "0.260&#8211;0.286", "1.196",
          "4.862&#8211;5.200"],
         ["events", "3 319", "84 683", "362 141"],
         ["wall clock (s)", "0.018", "0.295", "1.379"]],
        "OMNeT++ results for the three configurations; sent = received in "
        "all runs (no loss).", [151, 100, 110, 110],
        align_right={1, 2, 3}))
    add(p("Fig. 11 shows the Qtenv graphical view of a live run: vehicles "
          "drive through a city grid while signed messages animate along the "
          "links. The mobility layer is display-only &#8212; every "
          "measurement in Table 4 is identical with and without it."))
    add(fig("qtenv_screenshot.png",
            "OMNeT++ Qtenv visualization of the General configuration: "
            "vehicles, RSU, TA and CSP in a city layout with packet "
            "animations along the links."))
    add(h2("7.4 Numerical audit of the published results"))
    add(p("Three inconsistencies were found while reproducing the numbers "
          "(Eq. 13 defines the reduction measure):"))
    add(bullet("<b>Sign cost.</b> With the paper&#8217;s own constants, "
               "5t<sub>u</sub> + 2t<sub>q</sub> + t<sub>qh</sub> = "
               "0.024 ms, not the stated 0.027 ms. The Section 7 "
               "percentages reproduce only with 0.027 ms, which suggests "
               "slightly different underlying constants; our own formula "
               "9t<sub>u</sub>+t<sub>qh</sub> (Table 1, last row) yields "
               "the corrected 0.024 ms directly."))
    add(bullet("<b>Zhou reduction.</b> Recomputing from the Table 1 "
               "formula gives 21.48%, not the published 28.66%; the other "
               "four reductions match exactly (Fig. 8)."))
    add(bullet("<b>Communication units.</b> The text of Section 6.5 states "
               "&#8220;&#8764;588 bits&#8221; while Table 3 reports "
               "&#8220;778 bytes&#8221; for the same scheme."))
    add(eq(FIGS / "eq11.png", 13))

    # ------------------------------------ 8. discussion / 9. conclusion ---
    add(h1("8. Discussion, Limitations and Future Work"))
    add(p("<b>Hardened cost.</b> The entanglement check adds one state "
          "comparison (t_cmp = 0.020 ms) per verification; the check can be "
          "amortized per pseudo-identity and epoch because the reference "
          "half changes only at setup. <b>Simulation realism.</b> The "
          "statevector backend is exact but classical: it validates algebra, "
          "not hardware noise; individual Bell halves are modeled by their "
          "correlated measurement outcomes (a documented deviation), and the "
          "Section 6.3 experiments are stochastic, so values fluctuate "
          "slightly between runs. <b>Vacuous claims.</b> Part of the Scyther "
          "success is vacuous (Count = 0); we report this explicitly rather "
          "than folding it into the headline. <b>Scalability.</b> The 200-OBU "
          "stress run extends the paper&#8217;s acknowledged gap, but "
          "larger fleets, highway topologies and legacy integration remain "
          "open. <b>Future work.</b> We are deriving reduced-cost formulas "
          "for the proposed scheme &#8212; hoisting the static key-state "
          "preparation out of signing, a single joint comparison per "
          "aggregate, and Pauli-frame verification, which exploits the fact "
          "that T acts as a bit-label permutation on basis states &#8212; to "
          "be validated against the same constants of [7] and measured in "
          "the artifact."))
    add(h1("9. Conclusion"))
    add(p("We fully re-implemented the quantum aggregate signature scheme of "
          "Prajapat et al., reproduced its tables, figures and experiments, "
          "and used the working artifact to assess it. The assessment found "
          "two real flaws &#8212; publicly forgeable verification and an "
          "attackable formal model &#8212; repaired both (hardened "
          "entanglement check; Lowe-style identity binding), verified the "
          "repair formally at 17/17 claims up to 2.18 million states per "
          "claim, validated the scheme end-to-end in a vehicular network "
          "simulation up to 200 OBUs, and audited three arithmetic "
          "inconsistencies in the published numbers. The complete artifact "
          "is provided so that every claim in this paper can be re-executed."))

    # ------------------------------------------------- references ---------
    add(h1("References"))
    refs = [
        "S. Prajapat, D. Kumar, M.S. Hossain, Secure quantum aggregate "
        "signature scheme for vehicular ad-hoc networks, Vehicular "
        "Communications 56 (2025) 100974.",
        "X. Wang, P. Zeng, G. Liu, K.-C. Li, Y. Liu, B. Hu, F. Palmieri, A "
        "privacy-preserving certificate-less aggregate signature scheme with "
        "detectable invalid signatures for VANETs, J. Inf. Secur. Appl. 89 "
        "(2025) 104001.",
        "F. Zhu, X. Yi, A. Abuadbba, I. Khalil, X. Huang, F. Xu, A "
        "security-enhanced certificateless conditional privacy-preserving "
        "authentication scheme for VANETs, IEEE T-ITS 24(10) (2023) "
        "10456&#8211;10466.",
        "Q. Yue, W. Jiang, H. Lei, A lightweight certificateless aggregate "
        "signature scheme without pairing for VANETs, Sci. Rep. 15(1) (2025) "
        "23663.",
        "X. Li, L. Zhou, X. Yin, J. Ning, A security-enhanced certificateless "
        "designated verifier aggregate signature scheme for HWMSNs in the "
        "YOSO model, IEEE IoT J. 11(6) (2023) 10865&#8211;10879.",
        "X. Zhou, M. Luo, P. Vijayakumar, C. Peng, D. He, Efficient "
        "certificateless conditional privacy-preserving authentication for "
        "VANETs, IEEE TVT 71(7) (2022) 7863&#8211;7875.",
        "S.M. Awais, W. Yucheng, K. Mahmood, M.J.F. Alenazi, A.K. Bashir, "
        "A.K. Das, P. Lorenz, Provably secure and lightweight authentication "
        "and key agreement protocol for fog-based VANETs, IEEE T-ITS 25(12) "
        "(2024) 21107&#8211;21116.",
        "S. Prajapat, D. Gautam, P. Kumar, S. Jangirala, A.K. Das, Y. Park, "
        "P. Lorenz, Secure lattice-based aggregate signature scheme for "
        "VANETs, IEEE TVT 73(9) (2024) 12370&#8211;12384.",
        "D. Boneh, B. Gentry, B. Lynn, H. Shacham, Aggregate and verifiably "
        "encrypted signatures from bilinear maps, EUROCRYPT 2003, 416&#8211;432.",
        "A. Shamir, Identity-based cryptosystems and signature schemes, "
        "CRYPTO 1984, 47&#8211;53.",
        "C.H. Bennett, G. Brassard, Quantum cryptography: Public key "
        "distribution and coin tossing, Proc. IEEE ICC 1984, 175&#8211;179.",
        "C.H. Bennett, G. Brassard, C. Cr&#233;peau, R. Jozsa, A. Peres, "
        "W.K. Wootters, Teleporting an unknown quantum state via dual "
        "classical and Einstein&#8211;Podolsky&#8211;Rosen channels, Phys. "
        "Rev. Lett. 70 (1993) 1895.",
        "A.K. Ekert, Quantum cryptography based on Bell&#8217;s theorem, "
        "Phys. Rev. Lett. 67 (1991) 661.",
        "J.S. Bell, On the Einstein Podolsky Rosen paradox, Physics 1 "
        "(1964) 195&#8211;200.",
        "W.K. Wootters, W.H. Zurek, A single quantum cannot be cloned, "
        "Nature 299 (1982) 802&#8211;803.",
        "C. Cremers, Scyther &#8212; Security Protocols: Analysis and "
        "Design, tool and manual, 2008.",
        "G. Lowe, Breaking and fixing the Needham-Schroeder public-key "
        "protocol using FDR, TACAS 1996, 147&#8211;166.",
        "Qiskit Contributors, Qiskit: An Open-source Framework for Quantum "
        "Computing, 2023.",
        "A. Varga, OMNeT++ Discrete Event Simulator, https://omnetpp.org.",
        "X. Yang, R. Liu, M. Wang, G. Chen, Identity-based aggregate "
        "signature scheme in VANET, ICMCCE 2019, 1046&#8211;10463.",
    ]
    for i, r in enumerate(refs, 1):
        add(Paragraph(f"[{i}]&nbsp;&nbsp;{r}", S["ref"]))

    # ------------------------------------------------ appendix ------------
    add(PageBreak())
    add(h1("Appendix A. Proof Transcripts"))
    add(p("Verbatim outputs of the four proof commands, regenerated on the "
          "reference machine (Windows 11, Python 3.14, Qiskit 2.5.2, Scyther "
          "1.3.0). Long lines are soft-wrapped only."))
    txt = (HERE / "transcripts.txt").read_text(encoding="utf-8")
    lines = txt.splitlines()
    current_title, current_body = None, []
    for ln in lines:
        if ln.startswith("# "):
            if current_title:
                add(transcript(current_title, "\n".join(current_body)))
            current_title = ln[2:].strip()
            current_body = []
        elif current_title is not None:
            s = ln.strip()
            if s and set(s) == {"="}:      # separator line
                continue
            current_body.append(ln)
    if current_title:
        add(transcript(current_title, "\n".join(current_body)))

    add(p("<b>Reproduction commands.</b> From the project root: "
          "<font face='Mono' size='8'>python run_all.py</font> (tests, "
          "attacks, tables, formal model), "
          "<font face='Mono' size='8'>python -m analysis.bench</font> "
          "(figures), <font face='Mono' size='8'>python -m "
          "scyther.run_scyther -r 3</font> (formal verification), and the "
          "OMNeT++ entry points <font face='Mono' size='8'>run_project.cmd "
          "General</font> / <font face='Mono' size='8'>run_gui.cmd "
          "General</font>."))

    doc.build(A4x)
    print(f"PDF written: {OUT}")


if __name__ == "__main__":
    build()
