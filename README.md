# Exact Optima for Three TimPassLib Instances

Feasible timetables and standalone offline lower-bound verifiers establishing exact global optima for three [TimPassLib](https://timpasslib.aalto.fi/) benchmarks: `Hamburg`, `regional`, and `metro`.

| Instance | Prior listed best | Prior lower bound | Optimal value | Improvement | Checker |
|---|---:|---:|---:|---:|---|
| [Hamburg](hamburg/) | `140,850,920` (B. Ramos, 31 Aug 2026) | `139,892,927` | **`140,833,625`** | `-17,295` | `cd hamburg && python3 run.py` |
| [regional](regional/) | `1,827,124` (F. Löbel, N. Lindner, 1 Sep 2025) | `1,804,642` | **`1,823,442`** | `-3,682` | `cd regional && python3 proof.py regional.zip` |
| [metro](metro/) | `11,990,257` (M. Hendriks, 18 Oct 2026) | `11,978,129` | **`11,987,906`** | `-2,351` | `cd metro && python3 -B audit.py .` |

## Requirements

Each verifier uses only the Python 3 standard library and a C++17 compiler named `c++`. No external solver or Python package is required for the lower-bound proofs. Running TimPassLib's official `verify.py` separately requires `networkx`.

Each instance takes under a minute on an ordinary laptop:
- `hamburg`: ~25 s (97,425-node partition certificate; also includes a 441-node certificate showing B. Ramos's `140,850,920` schedule is Pareto-efficient across the 2,030 OD pairs, and that the global optimum is unique up to a common clock shift).
- `regional`: ~2 s (disjoint passenger-group bounds with positive slack allowed on all drive and wait activities; see [regional/PROOF.md](regional/PROOF.md)).
- `metro`: ~30 s (raw-event walk enumeration, modular residue bounds, and an exact contradiction closing the final 75-unit gap; the optimal OD cost vector is unique, with at least 16 distinct optimal schedules verified by `multiplicity.py`).

## Official `verify.py` checks

All three submitted timetables (`hamburg/140833625_Timetable.csv`, `regional/1823442_Timetable.csv`, `metro/11987906_Timetable.csv`) include the `# event_id; time` header specified on [timpasslib.aalto.fi/format.html](https://timpasslib.aalto.fi/format.html) and pass the official `verify.py` (`SHA-256: 51d10d2ad6ad681657f0756285cb06234339c8a7d7490c059ccccfdee5ed9991`):

- `Hamburg`: `Objective: 140833625 (14.53 per passenger).`
- `regional`: `Objective: 1823442 (5.59 per passenger).`
- `metro`: `Objective: 11987906 (189.31 per passenger).`

## Sources and licenses

- Benchmark formulation and instances: P. Schiewe, M. Goerigk, and N. Lindner, *Introducing TimPassLib — A library for integrated periodic timetabling and passenger routing*, Oper. Res. Forum 4, 64 (2023), [doi:10.1007/s43069-023-00244-1](https://doi.org/10.1007/s43069-023-00244-1).
- `hamburg/data/*`: unmodified contents of `Hamburg.zip` from TimPassLib, originally derived from Deutsche Bahn AG open data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- `regional/regional.zip` and `metro/metro.zip`: unmodified TimPassLib archives derived from LinTim under the MIT license.
- `metro/11987906_Timetable.csv` shifts 130 of the 964 events in M. Hendriks's `11990257` timetable (`metro/upper.zip`).
