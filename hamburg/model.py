"""Optional CP-SAT cross-check and reduced-cost definitions for the C++ engine."""

import sys
from collections import defaultdict

from inspect_structure import activities, labels, read
from routes import make_routes

base = dict(read("Hamburg-140850920-Timetable"))
period = 10
K = {}
D = {}
B = {}
used = defaultdict(list)
for i, t, x, y, l, u in activities:
    s = (base[y] - base[x] - l) % period
    assert s <= u - l
    k = (labels[x], labels[y], s)
    D[k] = min(D.get(k, period - 1), u - l)
    K[i] = k
    used[k].append(i)
    B[i] = s


def groups():
    groups = defaultdict(int)
    offset = 0
    for s, t, w, res in make_routes():
        c = res[0][0]
        paths = set((v - c, tuple(sorted(K[i] for i in k))) for v, k in res)
        key = tuple(sorted(paths))
        groups[key] += w
        offset += w * c
    return offset, groups


if __name__ == "__main__":
    flavor = sys.argv[2] if len(sys.argv) > 2 else "solve"
    assert flavor in ("solve", "protect", "min_affected")
    from ortools.sat.python import cp_model as cp

    offset, g = groups()
    print("offset", offset, "groups", len(g), "n alternatives", sum(len(k) for k in g))
    print(
        "dup activities",
        [(k, v) for k, v in used.items() if len(v) > 1 and D[k] > 0][:12],
    )
    model = cp.CpModel()
    shifts = {i: model.new_int_var(0, 9, f"t{i}") for i in sorted(set(labels.values()))}
    model.add(shifts[83] == 0)
    for x in shifts.values():
        model.add_hint(x, 0)
    slacks = {}
    for k, d in D.items():
        x, y, s = k
        if x == y:
            slacks[k] = s
        else:
            z = model.new_int_var(0, d, str(k))
            slacks[k] = z
            h = model.new_int_var(-1, 1, f"wrap{k}")
            model.add(z == s + shifts[y] - shifts[x] + period * h)
            model.add_hint(z, s)
            model.add_hint(h, 0)
    obj = offset
    harm = 0
    for j, (paths, w) in enumerate(g.items()):
        val = lambda a: a[0] + sum(slacks[i] for i in a[1])
        if flavor == "solve" and len(paths) == 1:
            obj += val(paths[0]) * w
        else:
            ub = min(c + sum(D[i] for i in path) for c, path in paths)
            z = model.new_int_var(0, ub, f"group{j}")
            model.add_min_equality(z, [val(p) for p in paths])
            model.add_hint(z, min(c + sum(i[2] for i in p) for c, p in paths))
            obj += z * w
            prior = min(c + sum(i[2] for i in p) for c, p in paths)
            if flavor == "protect":
                model.add(z <= prior)
            elif flavor == "min_affected":
                hurts = model.new_bool_var("worse" + str(j))
                model.add(z <= prior).only_enforce_if(hurts.Not())
                model.add(z >= prior + 1).only_enforce_if(hurts)
                harm += w * hurts
    if flavor != "min_affected":
        model.minimize(obj)
    else:
        model.add(obj == 140833625)
        model.minimize(harm)
    model.add(obj <= 140850920)
    solver = cp.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.max_deterministic_time = float(sys.argv[1])
    solver.parameters.log_search_progress = True
    status = solver.solve(model)
    if status in (cp.OPTIMAL, cp.FEASIBLE):
        with open("recomputed-" + flavor + ".csv", "w") as f:
            for k, v in labels.items():
                print(f"{k}; {(base[k] + solver.value(shifts[v])) % 10}", file=f)
        print("cost", solver.objective_value, "bound", solver.best_objective_bound)
