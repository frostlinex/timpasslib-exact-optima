"""Compile residue bounds from the raw Bellman traces."""
from collections import defaultdict
from itertools import product
from paths import PHASES, LIMIT, SIDE, MID, Metro, DEFAULT

A, B = (25,28), (26,28)
BRIDGES = (373,515)
SLOT = {u:i for i,u in enumerate(PHASES)}
CORES = set(PHASES[:-2])

# A charge record is (slot,slot,flavor,prices,subcharges).
# flavors are 0 for an elementary interval, +1/-1 for the left/right
# share of a bridge, and 2 for a telescoping sum of adjacent intervals.
def charges(case, trace, core_only):
    labels = tuple(a for a,c,z in trace)
    assert len(set(labels)) == len(labels)
    pieces = {}
    # Partition each five-activity bridge into its first two arcs and
    # its final three. Every used share is present as a physical subwalk.
    for u in BRIDGES:
        whole = tuple(range(u,u+6))
        assert all(len(case.bounds[a,a+1])==1 for a in whole[:-1])
        arc = [next(iter(case.bounds[a,a+1])) for a in whole[:-1]]
        assert all(k!='change' for l,h,k in arc) and sum(l for l,h,k in arc)==52
        for start,end,sign in [(u,u+2,1),(u+2,u+5,-1)]:
            match = tuple(range(start,end+1))
            if start not in labels:
                continue
            i = labels.index(start)
            if labels[i:i+len(match)] != match:
                continue
            for j in range(i,i+len(match)-1):
                x,t,_ = trace[j]
                y,h,ch = trace[j+1]
                assert x+1==y and not ch and h-t==arc[x-u][0]
            pieces[i] = (i+len(match)-1, (SLOT[u],SLOT[u+5],sign,tuple((i-52)%30 for i in range(30)),()))
    # Independent lower bounds on intervals between observed phases.
    keep = [i for i,u in enumerate(labels) if u in SLOT]
    for i,j in zip(keep, keep[1:]):
        if set(labels[i+1:j]) & MID:
            continue
        assert set(labels[i+1:j])<=SIDE
        x,c,_ = trace[i]
        y,e,_ = trace[j]
        if core_only and (j>i+1 or x not in CORES or y not in CORES):
            continue
        mod = 30 if x in CORES and y in CORES else 10
        if not any(r[2] for r in trace[i+1:j+1]):
            diff = {0}
        else:
            diff = {b-a for a,b in product(case.offsets[x],case.offsets[y])}
        values = tuple(min((a+off+c-e)%mod for off in diff) for a in range(30))
        assert i not in pieces
        pieces[i] = (j, (SLOT[x],SLOT[y],0,values,()))
    # Whenever two known 30-period marks frame contiguous ordinary charges,
    # their joint delay has a known residue. Unknown charges may be dropped.
    line2 = [i for i,u in enumerate(labels) if u in CORES and all(o%30==0 for o in case.offsets[u])]
    for first,last in zip(line2,line2[1:]):
        loc = first
        order = []
        while loc<last and loc in pieces and pieces[loc][1][2]==0:
            order.append(loc)
            loc = pieces[loc][0]
        if loc!=last or len(order)<2:
            continue
        seq = tuple(pieces.pop(i)[1] for i in order)
        delta = trace[last][1]-trace[first][1]
        pieces[first] = (last,(SLOT[labels[first]],SLOT[labels[last]],2,
                               tuple((a-delta)%30 for a in range(30)),seq))
    assert all(pieces[i][0]<=j for i,j in zip(sorted(pieces),sorted(pieces)[1:]))
    return tuple(sorted(c for j,c in pieces.values()))

def compile_groups(case,groups,core_only=False):
    out={}
    for g,ps in groups.items():
        assert (A in ps)==(B in ps)
        routes = tuple((k, charges(case,seq,core_only)) for k,seq in g)
        out[g]=(sum(case.od[p] for p in ps), int(A in ps), routes)
    return out

def trim(c,depth):
    a,b,kind,table,parts = c
    if kind!=2:
        return (c,) if a<depth and b<depth else ()
    keep = tuple(s for z in parts for s in trim(z,depth))
    if a<depth and b<depth:
        return ((a,b,kind,table,keep),)
    return keep

def emit(compiled,stream):
    def line(*items):
        print(*items,file=stream)
    splits = {max(SLOT[u],SLOT[u+5]): (SLOT[u],SLOT[u+5]) for u in BRIDGES}
    line(len(PHASES))
    for depth,u in enumerate(PHASES,1):
        # Rebuild each level directly from the full route list.
        clauses=defaultdict(lambda:[0,0])
        for n,tag,routes in compiled.values():
            full = {(k,tuple(sorted(s for c in cs for s in trim(c,depth)))) for k,cs in routes}
            if (0,()) in full:
                continue
            lhs = tuple(sorted(full))
            clauses[lhs][0]+=n
            clauses[lhs][1]+=tag
        factors = {c for lhs in clauses for k,cs in lhs for c in cs}
        factors |= {s for c in factors for s in c[-1]}
        source = sorted(factors,key=lambda c:(c[2]==2,c))
        index = {c:id for id,c in enumerate(source,1)}
        line(1 if depth==1 else 30 if u in CORES else 10, *splits.get(depth-1,(-1,-1)),len(source),len(clauses))
        for a,b,kind,table,parts in source:
            line(a,b,kind,*table,len(parts),*(index[s] for s in parts))
        for lhs,(n,tag) in sorted(clauses.items(),key=lambda x:-x[1][0]):
            line(n,tag,len(lhs))
            for k,cs in lhs:
                line(k,len(cs),*(index[c] for c in cs))

def price(rules,t,split):
    val = [t[u] for u in PHASES]
    def one(c):
        a,b,kind,table,parts = c
        r=table[(val[b]-val[a])%30]
        if kind==0:
            return r
        if kind==2:
            sub = sum(one(t) for t in parts)
            return next(v for v in range(sub,sub+30) if v%30==r)
        first = split[PHASES[a]]
        assert 0<=first<=r
        return first if kind>0 else r-first
    return min([LIMIT]+[k+sum(one(c) for c in cs) for k,cs in rules])
