# OMNeT++ classical-channel simulation (paper Section 6.1)

Models the classical (DSRC/IEEE 802.11p) side of the protocol: TA key
distribution (Algorithm 1), OBU signing and transmission (Algorithm 2),
RSU aggregation (Algorithm 3) and TA/CSP batch verification (Algorithm 4),
on the paper's benchmark topology of **46 OBUs** around one RSU.

An optional **hardened** mode (`[Config Hardened]`) turns on the
entanglement check: the OBU attaches the 8-qubit auth register (16
teleported bits, 2 per qubit) and TA/CSP verification adds
t_cmp = 0.020 ms per signer (0.046 ms/signer total; sign cost
0.088 ms from our formula 41*tu + 16*tq + tqh).

## Files

| File | Contents |
|------|----------|
| `vanet/network.ned`   | Topology: TA, RSU, CSP, 46 OBUs, DSRC links |
| `vanet/modules.ned`   | Simple-module declarations with parameters |
| `vanet/VanetNode.cc`  | OBU: signs beacons (0.027 ms literal / 0.088 ms hardened) |
| `vanet/RSU.cc`        | Sliding-window aggregation into `\|S_agg>` |
| `vanet/TA.cc`         | Key distribution + Algorithm 4 verification (+ entanglement check when hardened) |
| `vanet/CSP.cc`        | Storage + batch verification statistics |
| `vanet/omnetpp.ini`   | 46-OBU benchmark config (+ Small/Stress/Hardened) |

## Build & run (Windows, OMNeT++ 6.0.3)

```bat
:: in the OMNeT++ MinGW shell (mingwenv.bat)
cd <project>\omnetpp\vanet
opp_makemake -f
make
opp_run -u Cmdenv -n . -c Small        :: smoke test
opp_run -u Cmdenv -n .                 :: full 46-OBU benchmark
```

Or use the helper: `build_and_run.bat Small|General|Stress|Hardened`.

## Outputs

Scalar files under `results/` contain per-phase statistics:
`signTime_ms`, `aggregateSize_bytes`, `signersPerAggregate`,
`taVerifyTime_ms`, `cspVerifyTime_ms`, `cspBytesLogged` - the inputs for
the paper's Figs. 6-8 comparisons. The Hardened run additionally records
`hardened` (0/1), `authBitsPerMsg` (16), `aggregateAuthBits` (16*k),
`taHardenedCheck_ms` / `cspHardenedCheck_ms` (0.020 ms * k).
