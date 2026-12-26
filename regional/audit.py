#!/usr/bin/env python3
"""Optional independent check of the enumeration and the seven-case argument.

Uses NumPy. Shares the graph and demand data builder with proof.py. Does not
compile or use the C++ search.
"""
from pathlib import Path
import argparse
import zipfile
import numpy as np
import proof

P = 30
T = 18800
phases = np.arange(P, dtype=np.int32)
infinity = 100000000


# Recreate the complete network from the instance, without merging repetitions.
# Use all-pairs Floyd-Warshall, dropping marked intermediate vertices whenever
# we need distances to the first or from the last marker on a path.
def raw_check(file, model, prior=None):
    with zipfile.ZipFile(file) as data:
        def rows(name):
            for line in data.read(name + ".csv").decode("ascii").splitlines():
                if line and not line.startswith("#"):
                    yield [v.strip(' "') for v in line.split(";")]
        od = {(int(s), int(t)): int(n) for s, t, n in rows("OD")}
        assert od == model.od
        graph = np.full((481, 481), 10**6, np.int32)
        np.fill_diagonal(graph, 0)
        labels = {k: k for k in range(1, 413)}
        for i, role, stop, *_ in rows("Events"):
            v, s = int(i), int(stop)
            if role == "departure":
                graph[412 + s, v] = 0
            else:
                graph[v, 446 + s] = 0
        # The 16 directed line starts independently reconstruct the witness.
        start = {(1, ">"): 0, (1, "<"): 28, (2, ">"): 48, (2, "<"): 32,
                 (3, ">"): 42, (3, "<"): 38, (4, ">"): 14, (4, "<"): 32,
                 (6, ">"): 48, (6, "<"): 30, (7, ">"): 30, (7, "<"): 30,
                 (9, ">"): 44, (9, "<"): 16, (13, ">"): 0, (13, "<"): 6}
        time = np.zeros(481, np.int32)
        for _, kind, u, v, l, h in rows("Activities"):
            u, v = int(u), int(v)
            if kind == "sync":
                labels[v] = u
            else:
                graph[u, v] = int(l)
        prev = None
        for i, _, _, line, direction, repetition in rows("Events"):
            key = int(line), direction, int(repetition)
            i = int(i)
            if key != prev:
                time[i] = (start[key[:2]] + 30 * (key[2] - 1)) % 60
            else:
                time[i] = (time[i - 1] + graph[i - 1, i]) % 60
            prev = key
        score_graph = graph.copy()
        for _, kind, u, v, l, h in rows("Activities"):
            u, v = int(u), int(v)
            length = (time[v] - time[u]) % 60 or 60
            assert int(l) <= length <= int(h)
            if kind != "sync":
                score_graph[u, v] = length
    timetable = np.loadtxt(proof.HERE / "1823442_Timetable.csv", delimiter=";", dtype=int)
    assert np.array_equal(timetable[:, 1], time[1:413])

    def closure(matrix, excluded=()):
        out = matrix.copy()
        tmp = np.empty_like(matrix)
        for k in range(1, 413):
            if k not in excluded:
                np.add(out[:, k, None], out[None, k, :], out=tmp)
                np.minimum(out, tmp, out=out)
        return out

    full = closure(graph)
    actual = closure(score_graph)
    for (s, t), base in model.base.items():
        assert full[412 + s, 446 + t] == base
    assert sum(n * int(actual[412 + s, 446 + t]) for (s, t), n in od.items()) == 1823442
    breakdown = np.loadtxt(proof.HERE / "od-costs.csv", delimiter=",", skiprows=1, dtype=int)
    assert len(breakdown) == len(od)
    assert set(map(tuple, breakdown[:, :2])) == set(od)
    for s, t, n, low, old, new, change, extra in breakdown:
        assert od[s, t] == n and full[412 + s, 446 + t] == low
        assert actual[412 + s, 446 + t] == new and (new - low) * n == extra
        assert (new - old) * n == change
    if prior:
        with zipfile.ZipFile(prior) as archive:
            old_tt = np.loadtxt(archive.open("1827124_Timetable.csv"), delimiter=";", dtype=int)
        assert np.array_equal(old_tt[:, 0], np.arange(1, 413))
        previous = graph.copy()
        for u, v in zip(*np.where((graph > 0) & (graph < 10**6))):
            previous[u, v] = (old_tt[v - 1, 1] - old_tt[u - 1, 1]) % 60 or 60
        old_dist = closure(previous)
        for s, t, _, _, old, *_ in breakdown:
            assert old_dist[412 + s, 446 + t] == old
        assert int(breakdown[:, 2] @ breakdown[:, 4]) == 1827124
        print("All 330 listed timetable costs independently reproduced.")
    groups = [(), (245, 325), (244, 324), (240, 320), (267, 299), (274, 306), proof.IN, proof.OUT]
    for extra in groups:
        projected = dict(model.projected(extra, od))
        mark = {u for u, v in labels.items() if v in proof.CORE + proof.FREE + extra}
        cut = closure(graph, mark)
        for (s, t), lower in model.base.items():
            x, y = 412 + s, 446 + t
            cap = min(29, int(cut[x, y]) - lower)
            terms = set()
            for u in mark:
                if cut[x, u] > lower + 29:
                    continue
                for v in mark:
                    gap = int(cut[x, u] + full[u, v] + cut[v, y]) - lower
                    if gap >= cap:
                        continue
                    a, b = labels[u], labels[v]
                    if a == b or a in proof.FREE or b in proof.FREE:
                        cap = gap
                    else:
                        terms.add((gap, a, b, int(full[u, v]) % P))
            terms = tuple(sorted(term for term in terms if term[0] < cap))
            expected_cap, expected_terms = projected.get((s, t), (0, ()))
            assert cap == expected_cap
            # Unmerged repetitions can offer more alternatives. Compare the
            # actual lower envelopes for every possible phase difference.
            def envelope(options):
                costs = {}
                for gap, a, b, delta in options:
                    row = costs.setdefault((a, b), [cap] * P)
                    for diff in range(P):
                        row[diff] = min(row[diff], gap + (diff - delta) % P)
                return costs
            assert envelope(terms) == envelope(expected_terms), (s, t, extra)
    print("Raw 412-event graph confirms both scores and all 2,640 projected OD rules.")


def consume(text):
    fields = iter(map(int, text.split()))

    def take(n):
        return tuple(next(fields) for _ in range(n))

    def table():
        result = []
        for _ in range(next(fields)):
            weight, cap, count = take(3)
            result.append((weight, cap, [take(4) for _ in range(count)]))
        return result

    assert next(fields) == T
    penalties = []
    for _ in range(2):
        i, j, _ = take(3)
        penalties.append((i, j, np.array(take(P))))
    tables = [table() for _ in range(6)]
    assert [take(3) for _ in range(6)] == [
        (1509, 360, 8), (1270, 70, 8), (1320, 203, 29),
        (3523, 360, 9), (2133, 70, 9), (1795, 54, 9)]
    assert take(2) == (616, 1795) and not list(fields)
    return penalties, tables


def value(table, x):
    total = 0
    for weight, cap, alts in table:
        best = cap
        for base, u, v, d in alts:
            cost = base + (x[v] - x[u] - d) % P if v in x and u in x else base
            best = np.minimum(best, cost)
        total = total + weight * best
    return total


def core_candidates(prices, table):
    # Breadth first. Recompute each lower bound, independently of the parent.
    order = (3, 360, 16, 19, 182, 175, 203, 210, 54, 57, 70, 339)
    assert set(order) == set(proof.CORE)
    values = np.zeros((1, 1), np.int16)
    for i in range(1, len(order)):
        rank = {k: j for j, k in enumerate(order[:i + 1])}
        live = []
        for weight, cap, alts in sorted(table, reverse=True):
            active = []
            for base, u, v, d in alts:
                if u in rank and v in rank:
                    active.append((base, rank[u], rank[v], d))
                else:
                    cap = min(base, cap)
            if cap:
                live.append((weight, cap, active))
        rows = []
        for start in range(0, len(values), 20000):
            subset = values[start:start + 20000]
            candidates = np.repeat(subset, P, axis=0)
            candidates = np.column_stack((candidates, np.tile(phases.astype(np.int16), len(subset))))
            cost = np.zeros(len(candidates), dtype=np.int64)
            for u, v, charges in prices:
                if v in rank:
                    cost += charges[(candidates[:, rank[v]] - candidates[:, rank[u]]) % P]
            for weight, cap, alts in live:
                if len(candidates) and np.count_nonzero(cost >= T) > len(cost) // 3:
                    valid = cost < T
                    candidates, cost = candidates[valid], cost[valid]
                best = np.full(len(cost), cap, np.int32)
                for base, u, v, d in alts:
                    best = np.minimum(best, base + (candidates[:, v] - candidates[:, u] - d) % P)
                cost += weight * best
            rows.append(candidates[cost < T])
        values = np.concatenate(rows)
        print(f"Fixing {order[i]:3} leaves {len(values):9} assignments")
    for row in values:
        x = dict(zip(order, map(int, row)))
        yield x, value(table, x) + sum(p[(x[v] - x[u]) % P] for u, v, p in prices)


def step(state, displacements):
    # Collapse independent travel intervals by min-plus dynamic programming.
    for axis in (1, 2):
        state = np.minimum.reduce([np.roll(state, delta, axis=axis) for delta in displacements])
    return state


def check(penalties, tables):
    base, out16, in16, in18, out12, in19 = tables
    counts = [0, 0, 0]
    for x, cost in core_candidates(penalties, base):
        counts[0] += 1

        def matrix(table, left, right):
            return value(table, {**x, left: phases[:, None], right: phases[None, :]})

        early = matrix(out12, 267, 299).min()
        if cost + early >= T:
            continue
        counts[1] += 1
        distance = (phases[None, None, :] - phases[:, None, None]) % P
        state = np.where((2 <= distance) & (distance <= 8), matrix(in18, 240, 320), infinity)
        state = step(state, range(4, 17)) + matrix(in16, 244, 324)
        state = step(state, range(1, 4)) + matrix(out16, 245, 325)
        profile = state.min(axis=(1, 2))
        if cost + early + profile.min() >= T:
            continue
        counts[2] += 1
        left = T - cost - profile.min()
        assert left <= 948
        possible_r = set(map(int, phases[cost + early + profile < T]))
        print(" ".join(str(x[k]) for k in proof.CORE), "|", cost, profile.min(), left)
        alpha, beta = (x[54] + 1) % P, (x[16] + 3) % P
        forced = (alpha + 7) % P
        # Evaluate the arrival table without relying on any exclusive routing
        # assumptions. At least one of the two arrivals at stop 19 is 'forced'.
        arr = matrix(in19, 274, 306)
        slots = set(map(int, phases[np.minimum(arr[:, forced], arr[forced, :]) < left]))
        assert slots <= set(range(14, 22))
        if alpha in (0, 1):
            # The service carrying the 10 -> 16 path cannot end in slots.
            allowed = (left - 1) // 616
            assert allowed <= 1
            assert not slots.intersection(t % P for t in range(beta + 7, beta + 26 + allowed))
            # It cannot cover any of the first three fast drives from 12.
            assert all((alpha - beta - miss) % P > 12 for miss in range(allowed + 1))
            # The other service must do so, then has only six extra minutes.
            assert not slots.intersection(range(alpha + 7, alpha + 14))
        elif x[203] == 10:
            assert alpha == 16 and not slots
        else:
            assert alpha == 16 and x[203] == 24
            arrivals = {(x[360] + 8) % P, (x[70] + 8) % P, (x[203] - 1) % P}
            assert arrivals == {7, 9, 23} and possible_r & arrivals == {7}
            assert x[182] == 21 and x[360] == 29
            # Only event 275 can leave at phase 8, requiring arrival 5..7.
            assert forced not in (5, 6, 7) and not slots.intersection({5, 6, 7})
    assert counts == [274, 120, 7]
    print("All seven cases excluded.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance", type=Path)
    parser.add_argument("--prior", type=Path, help="TimPassLib 1827124_Timetable.zip")
    args = parser.parse_args()
    g, spans, od, result = proof.read(args.instance, proof.HERE / "1823442_Timetable.csv")
    model = proof.Bound(g, spans, od)
    assert result == model.baseline + T
    raw_check(args.instance, model, args.prior)
    check(*consume(model.prepare(T)))
