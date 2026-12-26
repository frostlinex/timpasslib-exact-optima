"""Independent raw-event reader, scoring and bounded Bellman expansion for metro."""
from collections import Counter, defaultdict, deque
from csv import reader
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

if not __debug__:
    raise SystemExit("Use Python without -O")

DEFAULT = Path(__file__).resolve().parent
LIMIT = 30
PHASES = (26,27,30,379,31,378,373,372,201,204,205,514,515,520,521,200,
          382,383,511,510,32,33,199,198,797,876)
MID = set(range(374,378)) | set(range(516,520))
SIDE = {base+i for base in (634,716,778,892) for i in range(4)}
MARKS = set(PHASES) | MID | SIDE

def rows(blob):
    for line in reader(blob.decode().splitlines(), delimiter=';', skipinitialspace=True):
        if line and not line[0].startswith('#'):
            yield tuple(int(x) if x.isnumeric() else x for x in line)

def read(file, expect):
    assert sha256(file.read_bytes()).hexdigest() == expect
    return file

class Metro:
    def __init__(self, root):
        src = read(root / 'metro.zip','233516fcbdb26c6105fbe41773f2cc9ccf42be59d8aa57626f3f53a5a0915b56')
        with ZipFile(src) as z:
            assert dict(rows(z.read('Config.csv'))) == dict(ptn_name='metro',period_length=150,ean_change_penalty=0)
            events = list(rows(z.read('Events.csv')))
            self.arcs = list(rows(z.read('Activities.csv')))
            self.od = {(s,t):n for s,t,n in rows(z.read('OD.csv'))}
        assert len(events)==964 and len(self.arcs)==3240
        assert len(self.od)==2385 and min(self.od.values())>0 and sum(self.od.values())==63323
        # Derive copies from line/direction/stop/type, then verify each link.
        cells = defaultdict(dict)
        self.starts = defaultdict(list)
        self.ends = defaultdict(list)
        for u,k,s,l,d,r in events:
            assert k in ('arrival','departure')
            cells[l,d,s,k][r] = u
            (self.starts if k=='departure' else self.ends)[s].append(u)
        self.rep, self.offset, self.offsets, sync = {}, {}, {}, set()
        for (l,d,s,k), cols in cells.items():
            jump, count = {1:(37,4),2:(30,5),3:(50,3),4:(50,3)}[l]
            assert set(cols)==set(range(1,count+1))
            for r,u in cols.items():
                self.rep[u] = cols[1]
                self.offset[u] = jump*(r-1)
                if r>1:
                    sync.add((cols[r-1],u,jump,jump))
            self.offsets[cols[1]] = tuple(jump*i for i in range(count))
        assert set(self.rep)==set(range(1,965)) and MARKS <= self.offsets.keys()
        self.adj = defaultdict(list)
        self.bounds = defaultdict(set)
        for i,k,u,v,l,h in self.arcs:
            assert 0 < l <= h < l+150
            if k=='sync':
                sync.remove((u,v,l,h))
                continue
            assert k in ('change','drive','wait')
            if k!='change':
                assert self.offset[u]==self.offset[v]
            self.adj[u].append((v,l,k=='change'))
            self.bounds[self.rep[u],self.rep[v]].add((l,h,k))
        assert not sync
        self.static,self.minima = self.score()
        ref = read(root/'upper.zip','53b56a194b3479cb6482aa661e2218f043046107d86209cff30f3605b20f2450')
        with ZipFile(ref) as z:
            self.ref = self.score(z.read('11990257_Timetable.csv'))[0]
        win = read(root/'11987906_Timetable.csv','7dc19da8ec3c438c97bf4870cbe2344c480fd3a1dfb58119195419777490d2ae')
        self.win = self.score(win.read_bytes())[0]
        scores = [sum(self.od[p]*cost[p] for p in self.od) for cost in (self.static,self.ref,self.win)]
        print("Static, reference, candidate",scores)
        assert scores == [11978129,11990257,11987906]
        for p in [(25,28),(26,28)]:
            assert self.static[p] == self.ref[p] == self.win[p]-28
        print("Raw OD differences",Counter((self.win[p]>self.ref[p])-(self.win[p]<self.ref[p]) for p in self.od))

    def score(self,times=None):
        if times is not None:
            parsed = list(rows(times))
            t = dict(parsed)
            assert len(parsed)==len(t) and set(t)==set(self.rep)
            assert all(0<=x<150 and isinstance(x,int) for x in t.values())
        adj = defaultdict(list)
        for _,kind,u,v,l,h in self.arcs:
            if times is None:
                cost = l
            else:
                # Check directly by listing all permissible durations.
                cost, = [d for d in range(l,h+1) if (t[u]+d)%150==t[v]]
            if kind!='sync':
                adj[u].append((v,cost))
        dist = {}
        for s,starts in self.starts.items():
            d = dist[s] = [10**8]*965
            for u in starts:
                d[u]=0
            todo = deque(starts)
            while todo:
                u = todo.popleft()
                for v,c in adj[u]:
                    if d[v] > d[u]+c:
                        d[v] = d[u]+c
                        todo.append(v)
        prices = {(s,t):min(dist[s][v] for v in self.ends[t]) for s,t in self.od}
        assert max(prices.values())<10000
        return prices,dist

    def expand(self):
        paths = {p:set() for p in self.od}
        walkcount = 0
        stations = {v:t for t,vs in self.ends.items() for v in vs}
        for s,starts in self.starts.items():
            # cells[c][u,trace,changed] counts walks of length c to raw event u.
            upper = max(self.static[p] for p in paths if p[0]==s) + LIMIT
            cells = [Counter() for _ in range(upper)]
            for u in starts:
                cells[0][u,(),False] += 1
            for elapsed,bucket in enumerate(cells):
                for (u,trace,changed),count in bucket.items():
                    label=self.rep[u]
                    if label in MARKS:
                        trace=trace+((label,elapsed,changed and bool(trace)),)
                        changed=False
                    if u in stations and (p:=(s,stations[u])) in self.od:
                        rest=elapsed-self.static[p]
                        if rest<LIMIT:
                            assert rest>=0
                            walkcount+=count
                            seq=tuple((x,y-trace[0][1],z) for x,y,z in trace)
                            paths[p].add((rest,seq))
                    for v,c,transfer in self.adj[u]:
                        later = elapsed+c
                        if later<upper and later<self.minima[s][v]+LIMIT:
                            cells[later][v,trace,changed or transfer] += count
                bucket.clear()
        groups=defaultdict(list)
        for p,routes in paths.items():
            key = tuple(sorted(routes))
            assert key and key[0][0]==0
            groups[key].append(p)
        print('Raw walks < static + 30',walkcount,'groups',len(groups),'distinct traces',sum(map(len,groups)))
        return groups
