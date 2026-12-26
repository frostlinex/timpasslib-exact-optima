# Regional TimPassLib — Exact Optimum (`1,823,442`)

**The global minimum is `1,823,442`.** On the [TimPassLib regional benchmark](https://timpasslib.aalto.fi/solutions.html#regional), `1823442_Timetable.csv` improves on the prior listed solution (`1,827,124` by F. Löbel and N. Lindner, 1 Sep 2025) by **3,682 passenger-minutes**, and `proof.py` with `enumerate.cpp` establishes a matching exact lower bound (`1,804,642 + 18,800 = 1,823,442`).

Compared with `1827124_Timetable.csv`, the schedule saves 11,764 passenger-minutes across 10 OD pairs, adds 8,082 across 12 pairs, and leaves the remaining 308 pairs unchanged (see [od-costs.csv](od-costs.csv)).

## Reproduce locally

Requires Python 3 (standard library only) and a C++17 compiler named `c++`.

```sh
python3 proof.py regional.zip
```

This checks `1823442_Timetable.csv` against all activity bounds, routes all 330 OD pairs, builds disjoint passenger-group lower bounds from the raw instance, compiles [enumerate.cpp](enumerate.cpp) in a temporary directory, and exhausts all cases that could strictly beat `1,823,442` (~2 seconds including compilation). Expected final lines:

```text
Core candidates 274, first filter 120, corridor filter 7, strictly improving survivors 0
Optimal value 1823442 = 1804642 + 18800
```

See [PROOF.md](PROOF.md) for the mathematical reductions (allowing positive slack on every drive and wait activity) and the explicit verification of the final seven cases.

## Additional checks

1. **Official TimPassLib verifier (`verify.py`):**
   ```sh
   unzip regional.zip -d regional
   python3 verify.py regional 1823442_Timetable.csv
   ```
   Output: `The timetable is feasible. Objective: 1823442 (5.59 per passenger).`

2. **Secondary audit (`audit.py`, requires `numpy`):**
   Reconstructs the witness from 16 line starts, checks projection formulas on the unmerged graph via Floyd–Warshall, and re-enumerates in an independent order:
   ```sh
   python3 audit.py regional.zip
   ```

## Input and witness checksums

See [SHA256SUMS](SHA256SUMS). Key digests:

| File | SHA-256 |
|---|---|
| `regional.zip` | `67cb17d32c93aa3e97f9dabec35b355a21475dcd7dcbda814f196cf8a3f66223` |
| `1823442_Timetable.csv` | `3c3c883f162515e00f5c154e9044c2b367455d33e64845d7c3f51b4e0e11c162` |

## Sources

- `regional.zip`: unmodified TimPassLib archive (LinTim, MIT license).
- P. Schiewe, M. Goerigk, and N. Lindner, *Introducing TimPassLib*, Oper. Res. Forum 4, 64 (2023), [doi:10.1007/s43069-023-00244-1](https://doi.org/10.1007/s43069-023-00244-1).
