"""Collect verbatim proof transcripts for the paper appendix.

Writes paper/transcripts.txt with four blocks delimited by '#'*70:
  1. pytest (unit tests)          2. attack suite
  3. Scyther -r 3                 4. forgery demonstration (literal vs hardened)
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "transcripts.txt"

SEP = "=" * 70


def block(title: str, cmd: list[str] | None, inline: str | None = None) -> str:
    if cmd:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                           timeout=900, encoding="utf-8", errors="replace")
        body = (p.stdout or "") + (p.stderr or "")
        # strip runpy warnings / progress noise
        body = "\n".join(l for l in body.splitlines()
                         if "RuntimeWarning" not in l and "runpy" not in l)
    else:
        body = inline or ""
    return f"{SEP}\n# {title}\n{SEP}\n{body.strip()}\n\n"


FORGERY = """\
from qiskit.quantum_info import Statevector
from crypto.keys import keygen
from crypto.signature import (T, verify_one, msg_to_bits, SignaturePart,
                              make_entangled_halves)

kp = keygen(n=16, identity='OBU-0'); kp.pid = 'PID-demo'
m = 'speed=130;loc=forged-zone'
_, bits = msg_to_bits(m, 16)

# attacker computes the signature from PUBLIC (y, w) only:
forged = SignaturePart(pid=kp.pid, identity='OBU-0',
                       data=T(Statevector.from_label(bits), kp.public),
                       auth=None, message=m)

literal = verify_one(forged, m, kp.public, reference=None)
print('[1] LITERAL  Algorithm 4 (paper as written): forgery accepted =', literal)

# hardened mode: verifier additionally holds the pre-shared reference half
_, ref, _ = make_entangled_halves(8, kp.pid)
hard_ok = verify_one(forged, m, kp.public, ref)          # no auth register
print('[2] HARDENED (ours): forged signature accepted =', hard_ok)

# honest signature under hardened mode still verifies
obu_reg, ref2, _ = make_entangled_halves(8, kp.pid)
auth, _ = __import__('quantum.teleportation', fromlist=['teleport_register']).teleport_register(obu_reg)
honest = SignaturePart(pid=kp.pid, identity='OBU-0',
                       data=T(Statevector.from_label(bits), kp.public),
                       auth=auth, message=m)
print('[3] HARDENED: honest signature accepted =',
      verify_one(honest, m, kp.public, ref2))
"""


def main() -> None:
    parts = [
        block("PROOF 1: unit tests  (python -m pytest tests -q)",
              [sys.executable, "-m", "pytest", "tests", "-q"]),
        block("PROOF 2: attack suite  (python -m attack.attacks)",
              [sys.executable, "-m", "attack.attacks"]),
        block("PROOF 3: Scyther formal verification  (-r 3)",
              [sys.executable, "-m", "scyther.run_scyther", "-r", "3"]),
        block("PROOF 4: forgery finding (literal accepts / hardened rejects)",
              None, inline=None),
    ]
    # proof 4 runs the snippet via -c
    p = subprocess.run([sys.executable, "-c", FORGERY], cwd=ROOT,
                       capture_output=True, text=True, timeout=300,
                       encoding="utf-8", errors="replace")
    parts[3] += ((p.stdout or "") + (p.stderr or "")).strip() + "\n\n"
    OUT.write_text("".join(parts), encoding="utf-8")
    print(f"transcripts written to {OUT}")


if __name__ == "__main__":
    main()
