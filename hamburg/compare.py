"""Re-evaluate generalized travel times separately for every OD in the public and new timetables."""

from collections import Counter, defaultdict
from csv import writer
from heapq import heappop, heappush

from inspect_structure import activities, events, od, read


def score(times):
    adj = defaultdict(list)
    for _, t, x, y, l, u in activities:
        d = l + ((times[y] - times[x] - l) % 10)
        assert l <= d <= u
        if t != "headway":
            adj[x].append((y, d + (5 if t == "change" else 0)))
    result = {}
    for src in sorted(set(s for s, t, w in od)):
        dist = defaultdict(lambda: 10**9)
        heap = []
        for e, (typ, stop, *_) in events.items():
            if stop == src and typ == "departure":
                dist[e] = 0
                heappush(heap, (0, e))
        while heap:
            d, e = heappop(heap)
            if d != dist[e]:
                continue
            for f, c in adj[e]:
                if d + c < dist[f]:
                    dist[f] = d + c
                    heappush(heap, (d + c, f))
        best = defaultdict(lambda: 10**9)
        for e, (typ, stop, *_) in events.items():
            if typ == "arrival":
                best[stop] = min(best[stop], dist[e])
        for s, t, w in od:
            if s == src:
                result[s, t] = best[t]
    return result


if __name__ == "__main__":
    old = score(dict(read("Hamburg-140850920-Timetable")))
    new = score(
        dict(
            tuple(map(int, row.split(";")))
            for row in open("140833625_Timetable.csv")
            if not row.startswith("#")
        )
    )
    counter = Counter()
    with open("passengers.csv", "w", newline="") as f:
        csv = writer(f)
        csv.writerow(
            [
                "origin",
                "destination",
                "weight",
                "listed_cost",
                "candidate_cost",
                "weighted_savings",
            ]
        )
        for s, t, w in od:
            diff = old[s, t] - new[s, t]
            csv.writerow([s, t, w, old[s, t], new[s, t], w * diff])
            tag = "better" if diff > 0 else "worse" if diff < 0 else "unchanged"
            counter[tag + " OD"] += 1
            counter[tag + " weight"] += w
            counter[tag + " total delta"] += w * diff
            counter["reference"] += w * old[s, t]
            counter["candidate"] += w * new[s, t]
    print(counter)
    print(
        "weighted fractional change",
        (counter["reference"] - counter["candidate"]) / counter["reference"],
    )
    print(
        "average change x 60",
        (counter["reference"] - counter["candidate"]) / 9694166 * 60,
    )
