"""Enumerate simple passenger paths with lower costs no larger than a robust upper bound.
Discard paths dominated for all possible independent arc costs. Grouped path signatures
help the search, while replay.cpp validates the entire lower bound without these assumptions.
"""

from collections import Counter, defaultdict
from heapq import heappop, heappush

from inspect_structure import activities, events, od

out = defaultdict(list)
rev = defaultdict(list)
starts = defaultdict(list)
ends = defaultdict(list)
for k, (t, s, *_) in events.items():
    (starts if t == "departure" else ends)[s].append(k)
delta = {}
for i, t, x, y, l, u in activities:
    if t == "headway":
        continue
    c = 5 if t == "change" else 0
    out[x].append((y, i, l + c, u + c))
    rev[y].append((x, i, l + c, u + c))
    delta[i] = u - l


def dij(target, upper=False):
    d = defaultdict(lambda: 10**6)
    heap = []
    for e in ends[target]:
        d[e] = 0
        heappush(heap, (0, e))
    while heap:
        dist, e = heappop(heap)
        if d[e] != dist:
            continue
        for f, i, l, u in rev[e]:
            dd = dist + (u if upper else l)
            if dd < d[f]:
                d[f] = dd
                heappush(heap, (dd, f))
    return d


def make_routes():
    by = defaultdict(list)
    for s, t, w in od:
        by[t].append((s, w))
    for t in sorted(by):
        lo = dij(t)
        hi = dij(t, True)
        for s, w in by[t]:
            best = min(hi[e] for e in starts[s])
            paths = {}

            def visit(e, path, cost, visited):
                if lo[e] + cost > best:
                    return
                if e in ends[t]:
                    key = tuple(sorted(path))
                    paths[key] = min(paths.get(key, 10**7), cost)
                    return
                for f, i, l, u in out[e]:
                    if f not in visited:
                        visit(f, path + [i] if u > l else path, cost + l, visited | {f})

            for x in starts[s]:
                visit(x, [], 0, {x})

            def keep(ids, c):
                for k, d in paths.items():
                    if k == ids:
                        continue
                    diff = d - c + sum(delta[j] for j in k if j not in ids)
                    if diff < 0 or (diff == 0 and (k < ids or c > d)):
                        return False
                return True

            res = tuple(sorted([(c, k) for k, c in paths.items() if keep(k, c)]))
            assert res
            yield (s, t, w, res)


if __name__ == "__main__":
    data = list(make_routes())
    print(
        "raw",
        len(data),
        Counter(len(res) for s, t, w, res in data),
        sum(w * min(c for c, k in res) for s, t, w, res in data),
    )
    groups = defaultdict(int)
    for s, t, w, res in data:
        c = res[0][0]
        key = tuple((v - c, k) for v, k in res)
        groups[key] += w
    print(
        "grouped",
        len(groups),
        Counter(map(len, groups)),
        sum(w for key, w in groups.items() if len(key) > 1),
    )
    print("variables", len(set(i for r in groups for _, p in r for i in p)))
    for key, w in sorted(groups.items(), key=lambda item: -item[1])[:20]:
        print(key, w)
