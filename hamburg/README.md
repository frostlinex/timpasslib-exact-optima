# Hamburg TimPassLib — Exact Optimum (`140,833,625`)

**The global minimum is `140,833,625`.** On the [TimPassLib Hamburg benchmark](https://timpasslib.aalto.fi/solutions.html#Hamburg), `140833625_Timetable.csv` attains `140,833,625`, and `replay.cpp` with `certificate.txt` proves no feasible timetable has a lower objective (previously listed best: `140,850,920` by B. Ramos on 31 Aug 2026; prior lower bound: `139,892,927`).

Every global optimum has the same travel cost for all 2,030 origin–destination pairs; in fact, the optimal timetable itself is unique up to a common clock shift (all 1,711 component pairs are fixed at the sole attaining leaf). Compared with the Ramos timetable, reducing total weighted travel cost by 17,295 requires increasing costs for 309 OD pairs:

| Change in modeled cost | OD pairs | Demand weight | Weighted cost reduction |
|---|---:|---:|---:|
| Falls | 336 | 279,526 | 504,159 |
| Unchanged | 1,385 | 9,177,716 | 0 |
| Rises | 309 | 236,924 | −486,864 |
| Total | 2,030 | 9,694,166 | 17,295 |

The second certificate (`certificate-protect.txt`) establishes that the Ramos timetable is Pareto-efficient across the 2,030 OD costs: if no OD pair may be made worse off than under Ramos, the minimum total remains `140,850,920`. See [passengers.csv](passengers.csv).

## Reproduce locally

Requires Python 3 and a C++17 compiler named `c++` (no external packages or solvers).

```sh
python3 run.py
```

This checks the SHA-256 hashes of the four original CSVs, the witness timetable, and `certificate.txt`, compiles [replay.cpp](replay.cpp) in a temporary directory, runs negative controls, and replays the full 97,425-node partition (~25 CPU seconds). Direct execution without the wrapper:

```sh
c++ -O3 -std=c++17 replay.cpp -o replay
./replay data 140833625_Timetable.csv certificate.txt
```

Expected output includes `ACCEPT minimum 140833625`, with exactly one leaf attaining that bound and zero attaining leaves with a different OD cost vector.

Optional extended checks (fetches the listed Ramos timetable and/or official `verify.py`, or accepts `--baseline` / `--verifier` for offline use):

```sh
python3 run.py --extended
python3 run.py --official --regenerate
```

## Proof summary

1. **Feasible witness:** Checks all 508 event times in `140833625_Timetable.csv` against every activity interval and recomputes shortest paths for all 2,030 OD pairs from the raw CSVs (`period_length = 10`, `ean_change_penalty = 5`, headway activities excluded from passenger routing).
2. **Complete binary partition:** `certificate.txt` encodes a 97,425-node decision tree in prefix order (`B u v r` branches on `(t[v] - t[u]) mod 10 == r` vs. `!= r`; `L` marks a leaf). Missing children and surplus records are rejected.
3. **Domain propagation:** Fixed-duration activities contract the 508 events into 59 rigid components. Pairwise difference sets mod 10 are intersected with activity bounds, branch decisions, and triangle composition `diff(i,k) ⊆ diff(i,j) + diff(j,k) mod 10`. Empty domains certify infeasibility (40 leaves).
4. **Leaf lower bounds:** At each of the 48,673 surviving leaves, every activity takes the minimum valid duration over its remaining difference domain, and all 2,030 OD shortest paths are recomputed from scratch on the full graph in integer arithmetic. Every surviving leaf has bound at least `140,833,625`, and the single attaining leaf matches the witness on every OD pair individually.
5. **Pareto efficiency (`certificate-protect.txt`):** Under the no-worsening upper bound per OD pair from the Ramos schedule, 220 of 221 leaves in the 441-node tree are ruled out and one attains `140,850,920`.

## Sources

- `data/*`: unmodified files from `Hamburg.zip` on [TimPassLib](https://timpasslib.aalto.fi/solutions.html#Hamburg), originally from Deutsche Bahn AG under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- P. Schiewe, M. Goerigk, and N. Lindner, *Introducing TimPassLib*, Oper. Res. Forum 4, 64 (2023), [doi:10.1007/s43069-023-00244-1](https://doi.org/10.1007/s43069-023-00244-1).
