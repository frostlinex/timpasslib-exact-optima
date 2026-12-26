"""Sixteen distinct optimal timetables, checked directly on the original events."""
from argparse import ArgumentParser
from collections import defaultdict
from itertools import product
from pathlib import Path
from paths import DEFAULT, Metro, rows

def canonical(case,t):
    # Compare multisets at each line/direction/stop/type, allowing even
    # independent copy relabeling at each event. A minimum over rotations
    # removes the arbitrary common clock origin.
    by_class=defaultdict(list)
    for v,x in t.items():
        by_class[case.rep[v]].append(x)
    classes=[by_class[k] for k in sorted(by_class)]
    return min(tuple(tuple(sorted((x+r)%150 for x in xs)) for xs in classes)
               for r in range(150))

def demonstrate(root):
    case=Metro(root)
    base=dict(rows((root/'11987906_Timetable.csv').read_bytes()))
    def candidate(a,b,c,d):
        def move(u):
            if 1<=u<=184:
                return a
            if 185<=u<=368:
                return b
            if u in (718,742,766):
                return c
            if u in (780,812,844):
                return d
            return 0
        t={u:(x+move(u))%150 for u,x in base.items()}
        data='\n'.join(f'{u}; {x}' for u,x in t.items()).encode()
        prices=case.score(data)[0]
        return t,prices
    seen=set()
    for moves in product((0,-37),(0,-37),(0,1),(0,1)):
        t,p=candidate(*moves)
        assert p==case.win
        key=canonical(case,t)
        assert key not in seen
        seen.add(key)
    print('Distinct after rotations and copy relabeling',len(seen))
    print('Every timetable is feasible with the same 2385 shortest journey costs')
    for moves,loss in [((0,0,2,0),420),((0,0,0,2),105)]:
        t,p=candidate(*moves)
        delta=sum(n*(p[q]-case.win[q]) for q,n in case.od.items())
        assert delta==loss
        print('Control',moves,'objective increase',delta)

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    demonstrate(parser.parse_args().root)
