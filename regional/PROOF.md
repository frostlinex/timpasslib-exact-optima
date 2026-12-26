# Proof of optimality for regional

**Claim.** For the [published instance](https://timpasslib.aalto.fi/data/regional.zip), the minimum total passenger time is **1,823,442**. The proof combines shortest-path inequalities with a finite search. All arithmetic in the primary verification is integer arithmetic.

## A feasible schedule

Use the following departure times for the first repetition in each direction. Run every drive and wait at its lower bound and add 30 to obtain the second repetition wherever present. Reduce event times modulo 60.

| Line | Forward | Reverse |
| --- | ---: | ---: |
| 1 | 0 | 28 |
| 2 | 48 | 32 |
| 3 | 42 | 38 |
| 4 | 14 | 32 |
| 6 | 48 | 30 |
| 7 | 30 | 30 |
| 9 | 44 | 16 |
| 13 | 0 | 6 |

This produces [all 412 event times](1823442_Timetable.csv). All 176 synchronization constraints hold. The 958 change activities permit any integer duration from 1 to 60. The [official verifier](verified.txt) and two local shortest-path implementations give the claimed objective.

## A bound from two events on a passenger path

For a directed activity with lower bound $\ell$ and times $t_u,t_v$, its duration is $\ell+[t_v-t_u-\ell]_{60}$, with $[z]_m$ denoting the least nonnegative residue modulo $m$. The change penalty is zero. Passengers can start at any departure of their origin station and finish at any arrival of their destination. Synchronization arcs are excluded from passenger routes. For each pair, we add a source connected to all its possible departures and a sink connected from all possible arrivals, with zero cost on the added arcs.

Write $p_u=[t_u-t_3]_{30}$. Two events synchronized 30 minutes apart have the same phase, so merge each such pair. This leaves 236 event vertices. Each passenger path still maps to a walk, and the merging can only introduce additional possibilities. We use this graph as a relaxation. Even services running once per hour are projected onto these phases. Their actual durations still satisfy the necessary congruences. Keep the entire unmerged graph to score the witness.

Give every original passenger arc its lower bound as its static length. Write $d(i,j)$ for the resulting shortest distance and $n_{st}$ for the demand of a station pair. The static sum is

$$
L_0=\sum_{s,t} n_{st} d(s,t)=1{,}804{,}642.
$$

We call the extra travel time over this baseline the **excess**. Suppose a timetable improves the witness. Its weighted excess must be **strictly less than 18,800**.

Mark some event vertices. Classify any passenger walk by its first and last marked vertices $u,v$. Define $a_s(u)$ as the minimum static cost from $s$ to $u$ without an earlier marked vertex, and $b_t(v)$ analogously for the suffix. On the middle part, durations telescope modulo 30. Its time must be at least $d(u,v)$ and congruent to $p_v-p_u$. Thus a lower bound for the unweighted excess of any walk in this class is

$$
a_s(u)+d(u,v)+b_t(v)-d(s,t)
       + [p_v-p_u-d(u,v)]_{30}.
$$

Take the minimum over all such pairs and the best static walk avoiding every mark. This covers walks with just one mark by setting $u=v$. We may replace a residue by zero whenever a phase is unavailable. We also cap the resulting lower bound at 29, which can only weaken it. The graph builder stops Dijkstra's search at marked vertices for the prefix and does the same in reverse for the suffix. It allows unrestricted intermediate paths in $d(u,v)$.

This bound retains the possibility of switching routes as the timetable changes. An origin–destination pair can charge its passenger count times the bound even when passengers split among different routes, since every route satisfies it.

## Charging slack on two sections of line 1

We reserve 16 origin–destination pairs for pricing drive and wait times on line 1. For a segment consisting of activities $i\to i+1$ for $a\le i<b$, let $s$ be the sum of their slacks over the lower bounds. These slacks are determined by the phases since each drive and wait has width below 30. The same applies to all synchronized copies.

For each assigned demand pair let $h$ be the smallest increase of static shortest distance found by deleting any single segment arc in the merged graph. A walk using all the arcs incurs excess at least $s$. A walk missing an arc incurs excess at least $h$. Therefore each passenger contributes at least $\min(s,h)$. Multiply by the corresponding demand and sum within each row.

| Events $a$ to $b$ | Station pairs charged |
| --- | --- |
| 3 to 6 | (2,6), (34,6) |
| 6 to 7 | (5,9) |
| 7 to 12 | (6,9) |
| 12 to 15 | (5,11), (6,11) |
| 15 to 16 | (10,11) |
| 57 to 66 | (11,5), (11,6), (13,5), (13,6), (14,5), (14,6) |
| 66 to 68 | (9,2), (9,5) |
| 68 to 70 | (6,2) |

For each row, consider every integer slack from zero to the sum of the widths. Combine consecutive rows by minimizing the sum of prices over all splits of the total slack. For the complete sections 3 to 16 and 57 to 70, minimize over total slacks compatible with the observed difference of endpoint phases. This gives two price tables indexed by that difference. The computation allows all slack values compatible with these necessary conditions.

## Enumeration and demand accounting

The twelve event IDs in the following list are the core marks, in the order of the primary search.

$$
(3,360,182,16,19,175,203,210,54,57,70,339).
$$

Fix $p_3=0$ by translation. Also mark events 112 and 135 with unknown phases. Apply the two-event bound to the 250 demand pairs remaining after reserving the other groups. Equal cost functions are merged by adding demands, yielding 38 terms. Add the two line 1 prices. At a partial assignment, replace all unresolved residues and prices by zero. Discard a branch only when this lower bound reaches 18,800. Of the $30^{11}$ possible vectors, **274** survive.

Apply the same formula with extra marks to the groups below. A product of sets denotes the positive-demand station pairs in their Cartesian product.

| Group | Extra marked events | Origin–destination pairs |
| --- | --- | --- |
| Departure at 12 | 267, 299 | (10,16), {12} × {30,31,33}, {13,14} × {16,18,19,20,21,22,34} |
| Departure at 16 | 245, 325 | (16,10), {16,18,19,20,21,22,34} × {13,14}, {30,31,33} × {12} |
| Arrival at 16 | 244, 324 | {3,4,30,31,33} × {16} |
| Arrival at 18 | 240, 320 | {3,4,5,6,30,31,33} × {18} |
| Arrival at 19 | 274, 306 | (18,5), (18,6), {16,18} × {3,4,31,33} |

The remaining six reserved pairs are (4,19), (6,19), (34,31), (34,33), (4,21) and (6,21). All groups are disjoint. The departure-at-12 group is used only as an initial filter. Its bound is dropped before reusing (10,16) and (13,21) for the final check.

First minimize the departure-at-12 cost over its $30^2$ phase pairs. Together with the core bound this leaves **120** vectors. Next use the two trains from 19 toward 12. Each travels from arrival at 18 to arrival at 16 in 4 to 16 minutes and waits 1 to 3 minutes at 16. Event 318 precedes event 320 by 2 to 8 minutes. Minimize the three relevant group costs together over those intervals. Keep a separate value for every phase of 318, denoted by $r$. A branch can be discarded as soon as its cost plus the core and departure-at-12 lower bounds reaches 18,800. This leaves **seven** possible vectors.

The primary checker enumerates the intervals directly. The [optional audit](audit.py) uses a breadth-first search with a different variable order and propagates minima over the travel intervals by dynamic programming. It also reconstructs the 412-event graph and checks the two-event cost functions using unmerged repetitions.

## Seven cases

In the table, $K$ includes the two line 1 prices, $C$ is the least cost of the three groups on the 19-to-12 corridor, and $B=18{,}800-K-C$. To improve the schedule, all remaining excess must total **less than** $B$. The columns of the vector follow the twelve IDs given above. The departure-at-12 filter has been dropped.

| Case | Phase vector | $K$ | $C$ | $B$ |
| --- | --- | ---: | ---: | ---: |
| 1 | 0 29 21 13 16 13 8 15 29 2 15 16 | 17,291 | 1,451 | 58 |
| 2 | 0 29 21 13 16 14 8 15 29 2 15 16 | 16,668 | 1,184 | 948 |
| 3 | 0 29 21 13 16 14 8 16 29 2 15 16 | 17,391 | 1,184 | 225 |
| 4 | 0 29 21 13 16 14 9 16 0 3 16 17 | 17,235 | 1,485 | 80 |
| 5 | 0 29 21 13 16 14 10 17 15 18 1 2 | 17,376 | 1,184 | 240 |
| 6 | 0 29 21 13 16 14 24 1 15 18 1 2 | 17,186 | 1,184 | 430 |
| 7 | 0 29 21 14 17 14 8 15 29 2 15 16 | 17,414 | 1,184 | 202 |

The following argument gives a short check independent of the C++ final enumeration. All times below are phases modulo 30.

### Two trains from 12 to 19

Their departure events at 12 are 267 and 299, and their corresponding arrival events at 19 are 274 and 306. Each train has four drives of 1 to 5 minutes and three waits of 1 to 3. It takes $7+s$ minutes with $0\le s\le22$.

The 1,795 passengers from 13 to 21 must be able to reach their static minimum since $B\le948$. Every minimum route visits event 54 and crosses each of the four drives of this corridor on one of its two trains. This can be checked by deleting event 54 or deleting the two copies of each drive and observing an increase of static distance. The program also checks that the marker must precede the drives. Set $\alpha=[p_{54}+1]_{30}$. At least one train must depart at $\alpha$ and at least one must arrive at $\alpha+7$. Each drive, indexed by $q=0,1,2,3$, must be available at phase $\alpha+2q$ and take one minute. Passengers may change trains.

The 616 passengers from 10 to 16 must have a route with excess at most one. Any route that close to minimum goes through event 16 before taking the first of these drives. The static detour for avoiding either requirement is at least two, checked by the same deletion test. Set $\beta=[p_{16}+3]_{30}$. That train must start at $\beta+m$ where $m\ge0$ and $m$ plus its first-drive slack is at most $\lfloor(B-1)/616\rfloor$.

For the 80 passengers from 18 to 5 and the 77 from 18 to 6, let

$$
d=\min_{i\in\{274,306\}} [21-p_i]_{30}.
$$

The two-event formula gives a combined lower bound of $80\min(d,8)+77\min(d,4)$, since both arrival events at 19 have static distance 9 to event 3. This reaches 948 if $d\ge8$. Therefore one of the two arrivals must lie in **14 through 21**. If $B\le80$, it must be exactly 21.

### Cases 1, 2, 3, 4 and 7

Here $\alpha$ is 0 or 1. The train required for the 10-to-16 passengers starts at 16 or 17. Its arrival time, before reducing modulo 30, is between 23 and 42, since the remaining six activities allow at most 18 minutes of slack and the start delay plus first-drive slack is at most one. It cannot arrive in phases 14 through 21.

Also, it cannot supply any of the first three minimum drives for the 13-to-21 passengers. To do so it would have to accumulate at least 13 extra minutes before one of those drives. At most 12 are available before the third. The other train must supply all three. After the third drive it has just one wait and one drive left, hence at most six more minutes of slack. Its arrival is at most $\alpha+13$. If $\alpha=0$ this is too early. If $\alpha=1$ we are in case 4, which requires an arrival at 21. Both possibilities are excluded.

### Case 5

Here $\alpha=16$, forcing an arrival at 23. The 566 passengers from 18 to 33 must also attain their static minimum since $B=240$. The two-event formula requires an arrival at $p_{203}-1=9$ for this trip. Neither 23 nor 9 lies in 14 through 21, so two arrivals cannot suffice.

### Case 6

The retained values of $r=p_{318}$ lie in 1 through 7 or 15 through 21, as recorded by the corridor calculation. Three further passenger groups force three arrival phases among events 318, 364 and 402.

| Demand group | Demand | Necessary phase at 19 |
| --- | ---: | ---: |
| 4 to 19 | 1,509 | $p_{360}+8=7$ modulo 30 |
| 6 to 19 | 1,270 | $p_{70}+8=9$ |
| 34 to 31 or 33 | 1,320 | $p_{203}-1=23$ |

For each row, every zero-excess alternative in the two-event formula requires the indicated phase. Missing the phase would therefore exceed $B=430$. It follows that $r=7$ and the other two phases are 9 and 23.

The 3,523 passengers from 4 to 21 require a departure at phase $p_{360}+9=8$ modulo 30 among events 275, 365, 403 and 183. Events 365 and 403 follow arrivals 364 and 402 after waits of 1 to 3 minutes. Event 183 follows event 182 at phase 21 with the same wait range. Only 275 can depart at phase 8. Its preceding arrival 274 is therefore in phases 5 through 7. The other arrival must be at 23 because $\alpha=16$. This excludes the required phase in 14 through 21.

All seven cases are impossible under the strict-improvement hypothesis. The timetable realizes $1{,}804{,}642+18{,}800=1{,}823{,}442$, completing the proof.
