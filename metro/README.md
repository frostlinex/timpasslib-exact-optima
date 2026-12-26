# Metro TimPassLib — Exact Optimum (`11,987,906`)

**The global minimum is `11,987,906`.** On the [TimPassLib metro benchmark](https://timpasslib.aalto.fi/solutions.html#metro), `11987906_Timetable.csv` improves on the prior listed best (`11,990,257` by M. Hendriks, 18 Oct 2026) by **2,351** (shifting 130 of the 964 events in Hendriks's posted schedule), and `audit.py` proves a matching exact lower bound (`11,978,129 + 9,777 = 11,987,906`).

Every optimal timetable produces the same vector of shortest journey costs across all 2,385 positive-demand OD pairs. Moreover, for each of the two rows $p \in \{(25,28), (26,28)\}$ separately, every feasible timetable satisfies

$$28(11{,}990{,}257 - F) \le 2351(d_p - d_p^0),$$

where $F$ is the total objective, $d_p$ is the shortest journey cost for $p$, and $d^0$ is the cost vector of Hendriks's `11990257` reference schedule. Equality holds only at the optimal and reference cost vectors. At least 16 distinct schedules (modulo common clock rotations and copy permutations) attain the optimum.

## Reproduce locally

Requires Python 3.10+ (standard library only, run without `-O` so assertions stay active) and a C++17 compiler named `c++`.

```sh
python3 -B audit.py .
```

The checker verifies the SHA-256 digests of `metro.zip`, `upper.zip`, and `11987906_Timetable.csv`, enumerates all qualifying raw walks, compiles [replay.cpp](replay.cpp) in a temporary directory, tests all 208,579,581 prefixes, and executes the final modular contradiction (~30 seconds).

To verify the 16 distinct optimal schedules:

```sh
python3 -B multiplicity.py .
```

## Proof summary

1. **Raw event scoring & walk enumeration (`paths.py`):** Checks all 964 events (`0..149`) and 3,240 activities (removing `sync` arcs from passenger routing), confirming `11,978,129` (static lower bound), `11,990,257` (reference), and `11,987,906` (optimal: 103 OD pairs improve, 5 worsen, 2,277 tie). A forward dynamic program on raw events with safe prefix cutoff $D_s(v) + 30$ enumerates all 6,116,712,693 qualifying raw walks into 754 alternatives across 210 groups.
2. **Modular residual bounds & 5-activity splits (`score.py`, `replay.cpp`):** Computes nonnegative residual lower bounds mod 30 / mod 10 with enclosing-residue rounding and explicit piece disjointness. On each 5-activity stretch beginning at 373 or 515 (widths `< 150`), all integer splits $a \in \{0, \dots, d\}$ are tried. Fixing event 26 to 0 by rotation, prefix search prunes only when ordinary excess exceeds `9,777` *and* modified excess exceeds `339,584`, leaving 4 ordinary survivors (excess `9,702`, residual gap `75`) and 8 modified survivors (excess `337,484`, residual gap `2,100`).
3. **Exact closure of the final 75 units (`close.py`):** Twelve groups each have weight $> 75$ and zero relaxed excess, forcing at least one zero-slack passenger per group. Across all 4 resulting modular cases, sets $A = 90 + S$ and $B = \phi + S$ ($S = \{0, 37, 74, 111\} \bmod 50$) are disjoint, forcing every trip in groups `(37,29)` (weight 15) and `(29,37)` (weight 60) to pay at least 1 extra unit: $15 + 60 = 75$, closing both gaps exactly and forcing uniqueness of the optimal OD cost vector.

## Distinct optimal timetables

Starting from `11987906_Timetable.csv`, independently applying shifts mod 150 to four disjoint event sets (`1..184` by `0/-37`; `185..368` by `0/-37`; `{718,742,766}` by `0/+1`; `{780,812,844}` by `0/+1`) yields 16 feasible schedules with identical optimal OD costs (`multiplicity.py`), distinct even modulo rotations and copy permutations.

## Checksums & sources

| File | SHA-256 |
|---|---|
| `metro.zip` | `233516fcbdb26c6105fbe41773f2cc9ccf42be59d8aa57626f3f53a5a0915b56` |
| `upper.zip` (M. Hendriks `11990257`) | `53b56a194b3479cb6482aa661e2218f043046107d86209cff30f3605b20f2450` |
| `11987906_Timetable.csv` | `7dc19da8ec3c438c97bf4870cbe2344c480fd3a1dfb58119195419777490d2ae` |

- `metro.zip`: unmodified TimPassLib archive (LinTim, MIT license).
- `upper.zip`: M. Hendriks's 18 Oct 2026 submission from [TimPassLib](https://timpasslib.aalto.fi/solutions.html#metro).
- P. Schiewe, M. Goerigk, and N. Lindner, *Introducing TimPassLib*, Oper. Res. Forum 4, 64 (2023), [doi:10.1007/s43069-023-00244-1](https://doi.org/10.1007/s43069-023-00244-1).
