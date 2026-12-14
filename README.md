# Quantum-Based Secured Signature Protocol for Vehicular Networks

Security assessment and reproducible implementation of:

> S. Prajapat, D. Kumar, M. S. Hossain, "Secure quantum aggregate signature scheme
> for vehicular ad-hoc networks", *Vehicular Communications* 56 (2025) 100974.
> https://doi.org/10.1016/j.vehcom.2025.100974

We rebuilt the published scheme from scratch (Qiskit), attacked it, and used the
working code as an assessment instrument: **two security flaws were found and
repaired**, and **three numerical errors** in the paper's cost model were documented.

## Headline results

| Check | Result |
|-------|--------|
| Unit tests | **43 / 43 passed** |
| Attack suite | **11 / 11 blocked** with hardened verification (literal spec: 10 / 11) |
| Formal verification (Scyther) | **17 / 17 claims verified**, up to 2.18 M states explored |
| BB84 sift efficiency | **49.9 %** (paper: 48 %, theory max: 50 %) |
| MITM detection | **1.00 at 46 qubits** (QBER 0.125 attacked vs 0.000 honest, threshold 0.03) |
| Total sign + verify cost | **0.0500 ms** — fastest of the seven schemes compared |
| Network (OMNeT++) | packet formula `778 + 52×k` reproduced exactly, **zero message loss** |

## System model

| Entity | Role |
|--------|------|
| **TA**  | Trusted Authority: generates quantum key pairs, distributes entangled pairs, traces pseudonyms, verifies |
| **OBU** | On-Board Unit (vehicle): signs vehicular messages `m_i` producing quantum signature `\|S_i⟩` |
| **RSU** | Roadside Unit: collects signatures, builds aggregate `\|S_agg⟩`, forwards to CSP |
| **CSP** | Cloud Service Provider: stores logs, batch-verifies aggregate signatures |

## Scheme

### Base scheme (paper Section 4)

1. **Setup (Alg. 1)** — TA: `K_priv_i = {a_i, b_i, c_i}`, `K_pub_i = f(a_i, b_i, c_i)`;
   entanglement shared TA↔OBU and OBU↔RSU; each OBU gets a pseudo-identity `PID_i`.
2. **Sign (Alg. 2)** — `|φ_i⟩ = |m_i⟩ ⊗ |α_i⟩`, `|α_i⟩ = σx^ai σz^bi σx^ci |0⟩`,
   `|S_i⟩ = T_i(|m_i⟩) = E(a_i ⊕ b_i) ⊗ F(b_i ⊕ c_i)`.
3. **Aggregate (Alg. 3)** — `|S_agg⟩ = ⊗_i |S_i⟩` (structural, no quantum gates).
4. **Verify (Alg. 4)** — for each `i`: `T_i^{-1}(|S_i⟩) ?= |m_i⟩`; accept iff all pass.
   ⚠ recovers `(y, w)` from **public data only** → Flaw 1.

### Our upgrades (flaws found and repaired)

- **Flaw 1 — public-value forgery:** Algorithm 4 decides from public values alone,
  so anyone can synthesize a valid-looking signature with no private key.
  **Fix — Algorithm 6 (hardened verification):** adds an entanglement correlation
  check `c_i = |⟨Φ⁺|C|Φ⁺⟩| ≥ θ` against the verifier's pre-shared Bell half;
  both checks must pass. Cost: 0.026 → 0.046 ms per signer.
- **Flaw 2 — session misbinding:** Scyther found an attack on the RSU session key
  in 7 events. **Fix — Algorithm 5 (identity-bound key agreement):** binds `ID_j`
  into the session-key derivation and nests the signature check inside the link-key
  encryption; mismatched identity → abort. Cost: one extra hash, O(1).

### Numerical audit of the published cost model

1. Printed sign cost **0.027 ms** does not follow the paper's own formula → `5t_u+2t_q+t_qh = 0.024 ms` (verify 0.026 reproduces exactly).
2. Zhou reduction printed **28.66 %** recomputes to **21.48 %** from the paper's own totals (the other four schemes match exactly).
3. Text states **588 bits**, table states **778 bytes** for the same packet.

## Layout

```
quantum/    qubits, Pauli gates (X/Z/H), Bell states, teleportation, BB84, swap test, measurement
crypto/     keygen, signing (T = F·E), aggregation, verification, pseudonym/tracing
vanet/      TA / OBU / RSU / CSP discrete-event simulation
attack/     attack suite — 11 attacks (Section 5.2)
analysis/   benchmarks, Tables 1-3, Figs. 4-10, cost audit, aggregate-table helpers
scyther/    SPDL model for formal verification (Section 5.3)
omnetpp/    OMNeT++ classical-channel simulation (Section 6.1)
tests/      pytest suite (43 tests)
```

## Quick start

```bash
pip install -r requirements.txt
python run_all.py               # full pipeline: tests + attacks + tables/figures + Scyther
pytest tests/ -q                # correctness + security tests (43 tests)
python -m analysis.bench        # performance tables & figures -> analysis/results/
python -m attack.attacks        # attack suite table (11 attacks)
python -m scyther.run_scyther   # formal verification claim table (17 claims)
omnetpp\build_and_run.bat       # OMNeT++ network benchmark (Small | General | Stress)
```

## Deliverables

- `project_results.ipynb` — results notebook, all outputs pre-executed
- `REPORT.md` — reproduction results, audit findings, documented deviations
- IEEE-format paper and UROP report (authored separately)

See `REPORT.md` for the reproduction results and documented deviations
from the paper's stated numbers.
