"""Emit a search-only text format with event components, slacks and grouped path costs."""

from model import D, groups, labels

offset, g = groups()
verts = sorted(set(labels.values()))
index = {v: i for i, v in enumerate(verts)}
print(len(verts), len(D), len(g), offset)
for v in verts:
    print(v)
ed = {k: i for i, k in enumerate(D)}
for (x, y, s), u in D.items():
    print(index[x], index[y], s, u)
for key, w in g.items():
    print(w, len(key))
    for c, p in key:
        print(c, len(p), *(ed[i] for i in p))
