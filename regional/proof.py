#!/usr/bin/env python3
"""Rebuild the regional lower-bound calculation from the TimPassLib input."""
import argparse
import hashlib
import heapq
import itertools
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PERIOD = 30
INF = 10**8
CORE = (3, 360, 182, 16, 19, 175, 203, 210, 54, 57, 70, 339)
FREE = (112, 135)
IN = (318, 364, 402)
OUT = (275, 365, 403, 183)


def rows(text):
    for line in text.splitlines():
        if line.strip() and not line.startswith("#"):
            yield tuple(s.strip(' "') for s in line.split(";"))


def read(instance, timetable):
    with zipfile.ZipFile(instance) as file:
        def load(name):
            return rows(file.read(name + ".csv").decode("ascii"))
        cfg = dict(load("Config"))
        assert cfg["ptn_name"] == "regional"
        assert int(cfg["period_length"]) == 2 * PERIOD and int(cfg["ean_change_penalty"]) == 0
        events = {int(a): (b, int(c)) for a, b, c, *_ in load("Events")}
        od = {(int(s), int(t)): int(w) for s, t, w in load("OD")}
        edges = [(kind, int(u), int(v), int(lo), int(hi))
                 for _, kind, u, v, lo, hi in load("Activities")]
    assert len(events) == 412 and len(edges) == 1520 and len(od) == 330
    assert sum(od.values()) == 325968 and min(od.values()) > 0
    tt = [(int(a), int(b)) for a, b in rows(timetable.read_text())]
    time = dict(tt)
    assert len(tt) == len(events) and time.keys() == events.keys()
    assert all(0 <= t < 60 for t in time.values())

    representative = {u: u for u in events}
    for name, u, v, lo, hi in edges:
        if name == "sync":
            assert lo == hi == PERIOD and u < v and events[u] == events[v]
            assert representative[u] == u and representative[v] == v
            representative[v] = u
    assert all(representative[k] == k for k in representative.values())
    assert len(set(representative.values())) == 236
    graph, witness = {}, {}
    spans = {}
    for kind, u, v, lo, hi in edges:
        duration = lo + (time[v] - time[u] - lo) % 60
        assert 0 < lo <= duration <= hi
        if kind == "sync":
            continue
        assert kind in ("drive", "wait", "change")
        assert (u, v) not in witness
        witness[u, v] = duration
        a, b = representative[u], representative[v]
        if kind in ("drive", "wait"):
            assert hi < PERIOD
            prior = spans.setdefault((a, b), (lo, hi))
            assert prior == (lo, hi)
        arc = (a, b)
        prior = graph.setdefault(arc, lo)
        assert prior == lo
    for u, (kind, station) in events.items():
        assert kind in ("departure", "arrival")
        for target, node in ((graph, representative[u]), (witness, u)):
            arc = (source(station), node) if kind == "departure" else (node, sink(station))
            target[arc] = 0
    exact = all_distances(witness, {source(s) for s, _ in od})
    objective = sum(n * exact[source(s)][sink(t)] for (s, t), n in od.items())
    return graph, spans, od, objective


def source(s):
    return -s


def sink(t):
    return -100 - t


def all_distances(edges, starts=None, stops=(), skip=()):
    graph = {}
    for (u, v), length in edges.items():
        if (u, v) not in skip:
            graph.setdefault(u, []).append((v, length))
    result = {}
    for start in starts if starts is not None else graph:
        queue, d = [(0, start)], {start: 0}
        while queue:
            dist, v = heapq.heappop(queue)
            if dist != d[v] or v in stops:
                continue
            for w, delta in graph.get(v, ()):
                alt = dist + delta
                if alt < d.get(w, INF):
                    d[w] = alt
                    heapq.heappush(queue, (alt, w))
        result[start] = d
    return result


class Bound:
    def __init__(self, edges, spans, od):
        self.edges, self.spans, self.od = edges, spans, od
        self.origins = {source(s) for s, t in od}
        self.reverse = {(v, u): d for (u, v), d in edges.items()}
        self.targets = {sink(t) for s, t in od}
        self.d = all_distances(edges)
        self.base = {(s, t): self.d[source(s)][sink(t)] for s, t in od}
        self.baseline = sum(n * self.base[k] for k, n in od.items())
        self.lines = []

    def emit(self, *numbers):
        self.lines.append(" ".join(map(str, numbers)))

    def product(self, starts, ends):
        return set(itertools.product(starts, ends)) & self.od.keys()

    def projected(self, extra, pairs):
        # Stop at the first marked event, in both the forward and reversed graph.
        marked = set(CORE + FREE + extra)
        pre = all_distances(self.edges, self.origins, stops=marked)
        post = all_distances(self.reverse, self.targets, stops=marked)
        for s, t in sorted(pairs):
            a, b = pre[source(s)], post[sink(t)]
            dist = self.base[s, t]
            cap = min(PERIOD - 1, a.get(sink(t), INF) - dist)
            alternatives = []
            for u in marked & a.keys():
                for v in marked & b.keys():
                    delta = self.d[u].get(v, INF)
                    excess = a[u] + delta + b[v] - dist
                    assert excess >= 0
                    if u == v or u in FREE or v in FREE:
                        cap = min(cap, excess)
                    else:
                        alternatives.append((excess, u, v, delta % PERIOD))
            keep = tuple(sorted(a for a in alternatives if a[0] < cap))
            if cap:
                assert keep and keep[0][0] == 0
                yield (s, t), (cap, keep)

    def projection_table(self, name, extra, pairs):
        weights = Counter()
        for key, rule in self.projected(extra, pairs):
            weights[rule] += self.od[key]
        print(f"{name:18} {len(pairs):3} available OD pairs, {len(weights):2} cost functions")
        self.emit(len(weights))
        for (cap, choices), weight in weights.items():
            self.emit(weight, cap, len(choices))
            for choice in choices:
                self.emit(*choice)

    def span(self, a, b):
        limits = [self.spans[u, u + 1] for u in range(a, b)]
        return tuple(map(sum, zip(*limits)))

    def price(self, segments, used):
        # OD sets are disjoint. A path either pays the slacks of all arcs in
        # its segment, or omits at least one arc and pays its static detour.
        first = segments[0][0]
        end = first
        dp = [0]
        for a, b, pairs in segments:
            assert a == end and b > a and used.isdisjoint(pairs)
            used.update(pairs)
            end = b
            lo, hi = self.span(a, b)
            prices = [0] * (hi - lo + 1)
            for s, t in pairs:
                detour = min(all_distances(self.edges, [source(s)], skip={(u, u + 1)})
                             [source(s)].get(sink(t), INF) - self.base[s, t]
                             for u in range(a, b))
                for slack in range(len(prices)):
                    prices[slack] += self.od[s, t] * min(slack, detour)
            new = [INF] * (len(dp) + len(prices) - 1)
            for x, old in enumerate(dp):
                for y, value in enumerate(prices):
                    new[x + y] = min(new[x + y], old + value)
            dp = new
        lower = self.span(first, end)[0]
        prices_by_residue = [INF] * PERIOD
        for slack, value in enumerate(dp):
            k = (lower + slack) % PERIOD
            prices_by_residue[k] = min(value, prices_by_residue[k])
        self.emit(first, end, lower, *prices_by_residue)

    def require(self, slots, pairs):
        # Every zero-loss choice in this group forces the same phase in one slot.
        ideal = set()
        group = dict(self.projected(slots, pairs))
        assert group.keys() == pairs
        for cap, entries in group.values():
            assert cap > 0
            for gap, u, v, delta in entries:
                if gap == 0:
                    if v in slots and u in CORE:
                        ideal.add((u, delta))
                    elif u in slots and v in CORE:
                        ideal.add((v, (-delta) % PERIOD))
                    else:
                        raise ValueError((u, v))
        assert len(ideal) == 1
        self.emit(sum(self.od[k] for k in pairs), *ideal.pop())

    def drive_cut(self, s, t, marker, j):
        # A route omitting the marker or both drives has at least cap excess.
        # If it sees the selected drive before the marker the same holds.
        arcs = {(j, j + 1), (j + 32, j + 33)}
        a, b = source(s), sink(t)
        skip_marker = {(x, y) for x, y in self.edges if y == marker}
        cap = min(all_distances(self.edges, [a], skip=removed)[a].get(b, INF)
                  for removed in (skip_marker, arcs))
        offset = set()
        for u, v in arcs:
            d = self.d[marker][u]
            assert self.d[a][marker] + d + self.edges[u, v] + self.d[v][b] == self.base[s, t]
            cap = min(cap, self.d[a][u] + self.edges[u, v] + self.d[v].get(marker, INF) + self.d[marker][b])
            offset.add(d)
        assert len(offset) == 1
        return cap - self.base[s, t], offset.pop()

    def prepare(self, target):
        self.emit(target)
        used = set()
        self.price([(3, 6, {(2, 6), (34, 6)}), (6, 7, {(5, 9)}), (7, 12, {(6, 9)}),
                    (12, 15, {(5, 11), (6, 11)}), (15, 16, {(10, 11)})], used)
        self.price([(57, 66, {(11, 5), (11, 6), (13, 5), (13, 6), (14, 5), (14, 6)}),
                    (66, 68, {(9, 2), (9, 5)}), (68, 70, {(6, 2)})], used)
        p = self.product
        tables = [
            ("Departures at 16", (245, 325), {(16, 10)}
                | p([16, 18, 19, 20, 21, 22, 34], [13, 14]) | p([30, 31, 33], [12])),
            ("Arrivals at 16", (244, 324), p([3, 4, 30, 31, 33], [16])),
            ("Arrivals at 18", (240, 320), p([3, 4, 5, 6, 30, 31, 33], [18])),
            ("Departures at 12", (267, 299), {(10, 16)} | p([12], [30, 31, 33])
                | p([13, 14], [16, 18, 19, 20, 21, 22, 34])),
            ("Arrivals at 19", (274, 306), {(18, 5), (18, 6)} | p([16, 18], [3, 4, 31, 33])),
        ]
        for name, extra, pairs in tables:
            assert pairs <= self.od.keys() and used.isdisjoint(pairs)
            used.update(pairs)
        incoming = [{(4, 19)}, {(6, 19)}, {(34, 31), (34, 33)}]
        outgoing = [{(4, 21)}, {(6, 21)}, {(13, 21)}]
        # The departures-at-12 filter is discarded before using either of
        # (10,16) or (13,21) in the final check.
        assert {(10, 16), (13, 21)} <= tables[3][2]
        for group in incoming + outgoing:
            assert used.intersection(group) <= {(13, 21)}
            used.update(group)
        self.projection_table("Core", (), self.od.keys() - used)
        for name, extra, pairs in tables:
            self.projection_table(name, extra, pairs)
        for group in incoming:
            self.require(IN, group)
        for group in outgoing:
            self.require(OUT, group)
        # Check all interval data used by the secondary enumeration.
        for a in [240, 320]:
            assert self.span(a, a + 4) == (4, 16)
            assert self.span(a + 4, a + 5) == (1, 3)
        assert self.span(318, 320) == (2, 8)
        for a in [274, 364, 402, 182]:
            assert self.span(a, a + 1) == (1, 3)
        for a in [267, 299]:
            assert [self.spans[u, u + 1] for u in range(a, a + 7)] == [(1, 5), (1, 3)] * 3 + [(1, 5)]
        for j in [267, 269, 271, 273]:
            cap, distance = self.drive_cut(13, 21, 54, j)
            assert cap >= 1 and distance == 1 + j - 267
        cap, distance = self.drive_cut(10, 16, 16, 267)
        assert cap >= 2 and distance == 3
        self.emit(self.od[10, 16], self.od[13, 21])
        return "\n".join(self.lines) + "\n"


def main():
    if not __debug__:
        raise RuntimeError("Run without -O, so all certificate checks are active.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance", type=Path)
    parser.add_argument("timetable", type=Path, nargs="?", default=HERE / "1823442_Timetable.csv")
    args = parser.parse_args()
    print("Input SHA256", hashlib.sha256(args.instance.read_bytes()).hexdigest())
    graph, spans, od, objective = read(args.instance, args.timetable)
    bound = Bound(graph, spans, od)
    print("Feasible objective", objective)
    print("Static distance bound", bound.baseline)
    target = objective - bound.baseline
    assert target == 18800 and bound.baseline == 1804642
    payload = bound.prepare(target)
    sys.stdout.flush()
    with tempfile.TemporaryDirectory() as folder:
        checker = str(Path(folder) / "enumerate")
        subprocess.run(["c++", "-std=c++17", "-O3", str(HERE / "enumerate.cpp"), "-o", checker], check=True)
        subprocess.run([checker], input=payload, text=True, check=True)
    print(f"Optimal value {objective} = {bound.baseline} + {target}")


if __name__ == "__main__":
    main()
