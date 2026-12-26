"""Merge activities fixed in time. Each component is labeled by its smallest event ID."""

from collections import Counter, defaultdict


def read(name):
    for line in open("data/" + name + ".csv"):
        if line.startswith("#"):
            continue
        yield [
            int(i) if i.strip().isnumeric() else i.strip().strip('"')
            for i in line.split(";")
        ]


events = {i: (t, s, l, d, f) for i, t, s, l, d, f in read("Events")}
activities = list(read("Activities"))
od = list(read("OD"))
labels = {i: i for i in events}
for i, t, x, y, l, u in activities:
    if l == u:
        top, bot = sorted([labels[x], labels[y]])
        for k in labels:
            if labels[k] == bot:
                labels[k] = top
adj = defaultdict(list)
for i, t, x, y, l, u in activities:
    if l != u and t != "change":
        adj[labels[x]].append((t[0], labels[y], u - l + 1))
        adj[labels[y]].append((t[0], labels[x], u - l + 1))
if __name__ == "__main__":
    for i, s in Counter(labels.values()).items():
        print(i, events[i][2:4], s, adj[i])
    print("Total", len(set(labels.values())))
