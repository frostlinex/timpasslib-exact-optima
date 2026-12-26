"""Twelve group necessities and a four-row arithmetic contradiction."""
from paths import PHASES
from score import BRIDGES, price, A, B

def explain(t, costs, groups):
    # Each assertion about times below is checked on *every* zero static
    # trace of a named group. Its identifier is one member OD, not its size.
    who = {p:g for g,ps in groups.items() for p in ps}
    def traces(p):
        g = who[p]
        n,tag,low = costs[g]
        assert n>75 and low==0 and not tag
        return [trace for k,trace in g if k==0]

    # For each zero-trace require a match to at least one whole pattern.
    # Groups of labels denote a disjunction within the pattern.
    def covers(p, *patterns, extra=False):
        if extra:
            pool = [trace for k,trace in who[p] if k==0]
        else:
            pool = traces(p)
        assert pool and patterns
        for seq in pool:
            def hit(pattern):
                start = {d-off for u,d,_ in seq for off,S in pattern[:1] if u in S}
                return any(all(any(u in S and d==off+z for u,d,_ in seq) for off,S in pattern) for z in start)
            assert any(hit(pattern) for pattern in patterns), (p,seq)

    assert t[26]==0
    for p,expected in [
        ((1,18), ((26,0),(27,10),(30,60),(31,70),(32,90),(33,100))),
        ((18,1), ((198,0),(199,10),(200,30),(201,40),(204,90),(205,100)))
    ]:
        for trace in traces(p):
            assert trace == tuple((u,d,False) for u,d in expected)
            assert all(t[u]==(t[expected[0][0]]+d)%30 for u,d in expected)
    U, W, X = {634,778}, {637,781}, {719,895}
    covers((7,48), ((0,{26}), (70,{379}), (345,{797})))
    covers((18,49), ((0,{198}), (38,W), (269,{797})))
    covers((37,18), ((0,U), (10,{33})))
    covers((37,1), ((0,U), (10,{199})))
    covers((31,41), ((0,{510}), (10,W)))
    covers((37,40), ((0,U), (38,W)))
    covers((1,37), ((0,{26}), (100,X)))
    covers((18,37), ((0,{198}), (10,X)))
    covers((48,18), ((0,{876}), (269,{33})))
    covers((48,37), ((0,{876}), (269,X)))
    pq,qp = (37,29),(29,37)
    covers(pq, ((0,U),(10,{199}),(40,{379})), ((0,U),(38,{511})), extra=True)
    covers(qp, ((0,{514}),(10,{31}),(40,X)), ((0,{382}),(38,X)), extra=True)
    assert costs[who[pq]]==(15,0,0) and costs[who[qp]]==(60,0,0)

    # A,B are the clock sets of events 32 and 198 in Z/50 after anchoring.
    R = (0,37,74,111)
    z, = [v for v in R if (v+70)%30==t[379]]
    b=(z+345-269)%50
    assert (b+269)%10==t[797]
    phi, = [v for v in range(t[198],150,30) if any((v+r)%50==b for r in R)]
    left = {(90+r)%50 for r in R}
    right = {(phi+r)%50 for r in R}
    assert left.isdisjoint(right) and b in right
    residues = {r%10 for r in left|right}
    # U must hit both left and right, so U is contained in their union.
    # W has b and a second residue absent from it. U must also hit W,
    # hence b is its only right entry. This rules out both pq families.
    assert (t[510]-28)%10 not in residues
    assert (t[511]-38)%10 not in residues
    assert (t[379]-40)%10 != b%10
    # X hits both left and right. Its only left entry y is forced by
    # the common 876 clock. This rules out both qp families.
    y, = [v for v in left if v%10==(t[876]+259)%10]
    assert (t[382]+28)%10 not in residues
    assert (t[514]+30)%10 != y%10
    return (t[379],t[198],phi,b,y), (who[pq],who[qp])

def check(case,groups,rules,rows):
    clocks=set()
    profiles=[set(),set()]
    counts=[0,0]
    for raw,modified,*phases in rows:
        assert len(phases)==len(PHASES)+2
        t=dict(zip(PHASES,phases))
        split=dict(zip(BRIDGES,phases[-2:]))
        costs={g:(n,tag,price(opts,t,split)) for g,(n,tag,opts) in rules.items()}
        assert raw==sum(n*c for n,tag,c in costs.values())
        assert modified==sum((28*n+2351*tag)*c for n,tag,c in costs.values())
        assert raw in (9702,12053) and modified==337484
        row,extras=explain(t,costs,groups)
        clocks.add(row)
        lb={p:case.static[p]+costs[g][2]+int(g in extras) for g,pairs in groups.items() for p in pairs}
        assert lb==case.win or lb==case.ref
        total=sum((lb[p]-case.static[p])*w for p,w in case.od.items())
        assert total==raw+75
        for p in (A,B):
            assert 28*total+2351*(lb[p]-case.static[p])==modified+2100==339584
        if raw<=9777:
            assert total==9777
            counts[0]+=1
            profiles[0].add(tuple(lb.items()))
        counts[1]+=1
        profiles[1].add(tuple(lb.items()))
    assert [len(s) for s in profiles]==[1,2]
    print('Clock cases (379, 198 residue, 198 lift, b, y)', sorted(clocks))
    print('At equality, survivors',counts,'and cost profiles',[len(s) for s in profiles])
    print('VERIFIED 11987906, and the sharp 2351/28 trade-off for each protected pair')
