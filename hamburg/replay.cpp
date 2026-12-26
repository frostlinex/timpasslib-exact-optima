// Standalone lower-bound checker for the 2023 TimPassLib Hamburg instance.
// It consumes the four original CSV files, a candidate and a binary partition.
// No search model, reference timetable, solver library or route list is used.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <iostream>
#include <limits>
#include <queue>
#include <sstream>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace {
using namespace std;
void check(bool ok, const string &what) {
    if (!ok) {
        cerr << "REJECT " << what << '\n';
        exit(1);
    }
}
constexpr int T = 10, E = 508, S = 68, K = 59;
constexpr int INF = 1000000, ALL = (1 << T) - 1;
using Mask = uint16_t;
int mod(int n) { return (n % T + T) % T; }
int singleton(int n) { return 1 << mod(n); }
int shift(Mask m, int d) {
    int n = mod(d);
    return ((m << n) | (m >> (T - n))) & ALL;
}
struct Arc {
    int u, v, lo, hi, penalty;
};
struct Trip {
    int target, count;
};
vector<Arc> edges;
vector<Trip> demand[S + 1];
vector<int> departures[S + 1], arrivals[S + 1];
vector<pair<int, int>> rigid[E + 1];
int part[E + 1], phase[E + 1], times[E + 1];
struct Ride {
    int to, cost;
};
vector<Ride> graph[E + 1];
Mask sums[1 << T][1 << T], inverse[1 << T];
void tables() {
    for (int a = 0; a <= ALL; ++a)
        for (int d = 0; d < T; ++d)
            if (a & singleton(d)) {
                inverse[a] |= singleton(-d);
                for (int b = 0; b <= ALL; ++b)
                    sums[a][b] |= shift(b, d);
            }
}
template <class F> void rows(string file, int count, F consume) {
    ifstream in(file);
    check(bool(in), "missing input " + file);
    string line;
    while (getline(in, line)) {
        if (line.empty() || line[0] == '#')
            continue;
        replace(line.begin(), line.end(), ';', ' ');
        replace(line.begin(), line.end(), '"', ' ');
        istringstream row(line);
        consume(row);
        check(!row.fail(), "bad row " + line);
        --count;
    }
    check(!count, "bad row count " + file);
}
void read_data(string dir, string submission) {
    bool period = false, penalty = false;
    rows(dir + "/Config.csv", 3, [&](auto &row) {
        string key;
        int value;
        row >> key;
        if (key == "period_length") {
            row >> value;
            period = (value == T);
        }
        if (key == "ean_change_penalty") {
            row >> value;
            penalty = (value == 5);
        }
    });
    check(period && penalty, "config mismatch");
    bool event_seen[E + 1] = {};
    rows(dir + "/Events.csv", E, [&](auto &row) {
        int id, stop;
        string type;
        row >> id >> type >> stop;
        check(1 <= id && id <= E && !event_seen[id] && 1 <= stop && stop <= S, "event");
        check(type == "departure" || type == "arrival", "event type");
        event_seen[id] = true;
        (type == "departure" ? departures[stop] : arrivals[stop]).push_back(id);
    });
    bool pair_seen[E + 1][E + 1] = {};
    rows(dir + "/Activities.csv", 823, [&](auto &row) {
        int id, u, v, lo, hi;
        string type;
        row >> id >> type >> u >> v >> lo >> hi;
        check(1 <= u && u <= E && 1 <= v && v <= E && !pair_seen[u][v], "invalid arc");
        pair_seen[u][v] = true;
        check(0 <= lo && lo <= hi && hi - lo < T, "duration");
        check(type == "headway" || type == "drive" || type == "wait" || type == "change",
              "activity type");
        edges.push_back({u, v, lo, hi, type == "headway" ? -1 : type == "change" ? 5 : 0});
        if (lo == hi) {
            rigid[u].push_back({v, lo});
            rigid[v].push_back({u, -lo});
        }
    });
    long long passengers = 0;
    bool od_seen[S + 1][S + 1] = {};
    rows(dir + "/OD.csv", 2030, [&](auto &row) {
        int from, to, w;
        row >> from >> to >> w;
        check(1 <= from && from <= S && 1 <= to && to <= S && w > 0 && !od_seen[from][to],
              "demand");
        od_seen[from][to] = true;
        passengers += w;
        demand[from].push_back({to, w});
    });
    check(passengers == 9694166, "passengers");
    fill(times, times + E + 1, -1);
    rows(submission, E, [&](auto &row) {
        int id, t;
        row >> id >> t;
        check(1 <= id && id <= E && times[id] < 0 && 0 <= t && t < T, "submission");
        times[id] = t;
    });
    fill(part, part + E + 1, -1);
    int k = 0;
    for (int r = 1; r <= E; ++r)
        if (part[r] < 0) {
            // Event time = component time + phase[event], modulo T.
            queue<int> q;
            q.push(r);
            part[r] = k;
            phase[r] = 0;
            while (!q.empty()) {
                int u = q.front();
                q.pop();
                for (auto [v, d] : rigid[u]) {
                    int p = mod(phase[u] + d);
                    if (part[v] < 0) {
                        part[v] = k;
                        phase[v] = p;
                        q.push(v);
                    }
                    check(part[v] == k && phase[v] == p, "rigid cycle");
                }
            }
            ++k;
        }
    check(k == K, "unexpected component count");
}
// D[i][j] contains all remaining possibilities for component j minus i.
// The only inference removes a difference that cannot be written as the
// sum of a difference to an intermediate component and one from it.
struct Domains {
    Mask D[K][K];
    Domains() {
        for (int i = 0; i < K; ++i)
            for (int j = 0; j < K; ++j)
                D[i][j] = i == j ? 1 : ALL;
    }
    bool restrict_pair(int i, int j, int mask) {
        vector<pair<int, int>> dirty;
        auto narrow = [&](int a, int b, int values) -> bool {
            Mask m = D[a][b] & values;
            if (!m)
                return false;
            if (m != D[a][b]) {
                D[a][b] = m;
                D[b][a] = inverse[m];
                dirty.emplace_back(a, b);
                dirty.emplace_back(b, a);
            }
            return true;
        };
        if (!narrow(i, j, mask))
            return false;
        while (!dirty.empty()) {
            auto [a, b] = dirty.back();
            dirty.pop_back();
            for (int c = 0; c < K; ++c)
                if (!narrow(a, c, sums[D[a][b]][D[b][c]]))
                    return false;
        }
        return true;
    }
    bool event_constraint(int u, int v, int possible) {
        return restrict_pair(part[u], part[v], shift(possible, phase[u] - phase[v]));
    }
    int difference(int u, int v) const { return shift(D[part[u]][part[v]], phase[v] - phase[u]); }
};
bool preserve = false, exceeds_cap = false;
int rejected_for_harm = 0;
int candidate_od[S + 1][S + 1] = {};
int differing_od = 0, optimal_bound_leaves = 0, differing_leaves = 0;
long long routed_cost(const Domains *domains) {
    differing_od = 0;
    exceeds_cap = false;
    // Relax all activities independently to their cheapest possible costs.
    // Every route in every completion is at least as expensive as here.
    for (auto &adj : graph)
        adj.clear();
    for (const auto &arc : edges) {
        auto [u, v, lo, hi, penalty] = arc;
        int duration;
        if (domains) {
            int options = domains->difference(u, v);
            duration = lo;
            while (duration <= hi && !(options & singleton(duration)))
                ++duration;
        } else {
            duration = lo + mod(times[v] - times[u] - lo);
        }
        if (duration > hi) {
            cerr << "bad duration " << u << ' ' << v << '\n';
            exit(1);
        }
        if (penalty >= 0)
            graph[u].push_back({v, duration + penalty});
    }
    long long answer = 0;
    // Label correction on all passenger arcs. No route pruning.
    for (int from = 1; from <= S; ++from)
        if (!demand[from].empty()) {
            int dist[E + 1];
            fill(dist, dist + E + 1, INF);
            bool queued[E + 1] = {};
            int fifo[E + 2], head = 0, tail = 0;
            auto relax = [&](int v, int d) {
                if (dist[v] <= d)
                    return;
                dist[v] = d;
                if (!queued[v]) {
                    queued[v] = true;
                    fifo[tail] = v;
                    tail = (tail + 1) % (E + 2);
                }
            };
            for (int start : departures[from])
                relax(start, 0);
            while (head != tail) {
                int u = fifo[head];
                head = (head + 1) % (E + 2);
                queued[u] = false;
                for (auto [v, c] : graph[u])
                    relax(v, dist[u] + c);
            }
            for (auto [target, w] : demand[from]) {
                int best = INF;
                for (int dest : arrivals[target])
                    best = min(best, dist[dest]);
                // Official checker assigns headways a finite, prohibitive cost.
                // This instance always has a cheaper headway-free path.
                if (best >= E * 15) {
                    cerr << "missing ordinary route\n";
                    exit(1);
                }
                if (!domains)
                    candidate_od[from][target] = best;
                else {
                    differing_od += (candidate_od[from][target] != best);
                    if (best > candidate_od[from][target])
                        exceeds_cap = true;
                }
                answer += 1LL * w * best;
            }
        }
    return answer;
}
int nodes = 0, empty_nodes = 0, cost_leaves = 0, maxdepth = 0;
long long target, lowest = numeric_limits<long long>::max();
void replay(istream &proof, const Domains &dom, bool possible, int depth) {
    ++nodes;
    maxdepth = max(depth, maxdepth);
    check(depth < 500, "excessive depth");
    string op;
    check(bool(proof >> op), "incomplete proof");
    if (op == "L") {
        if (!possible) {
            ++empty_nodes;
            return;
        }
        long long bound = routed_cost(&dom);
        if (preserve && exceeds_cap) {
            ++rejected_for_harm;
            return;
        }
        lowest = min(lowest, bound);
        if (bound == target) {
            ++optimal_bound_leaves;
            if (differing_od > 0)
                ++differing_leaves;
        }
        if (bound < target) {
            cerr << "REJECT leaf " << nodes << " lower bound " << bound << " < " << target << '\n';
            exit(1);
        }
        ++cost_leaves;
        if (cost_leaves % 10000 == 0)
            cerr << "checked " << cost_leaves << " leaves after "
                 << clock() / double(CLOCKS_PER_SEC) << " CPU s\n";
        return;
    }
    check(op == "B", "invalid operation");
    int u, v, r;
    check(bool(proof >> u >> v >> r), "invalid branch");
    check(1 <= u && u <= E && 1 <= v && v <= E && 0 <= r && r < T, "branch range");
    // Every timetable falls into exactly one of the two children.
    for (int options : {singleton(r), ALL ^ singleton(r)}) {
        Domains child = dom;
        bool survives = possible && child.event_constraint(u, v, options);
        replay(proof, child, survives, depth + 1);
    }
}
} // namespace
int main(int argc, char **argv) {
    preserve = (argc == 5 && string(argv[4]) == "--protect");
    check(argc == 4 || preserve,
          "usage: replay input-dir candidate.csv certificate.txt [--protect]");
    tables();
    read_data(argv[1], argv[2]);
    target = routed_cost(nullptr);
    cout << "Candidate feasible, full objective " << target << endl;
    Domains root;
    for (auto [u, v, lo, hi, penalty] : edges) {
        int options = 0;
        for (int d = lo; d <= hi; ++d)
            options |= singleton(d);
        check(root.event_constraint(u, v, options), "inconsistent instance");
    }
    cout << "Relaxed objective at root " << routed_cost(&root) << endl;
    ifstream proof(argv[3]);
    replay(proof, root, true, 0);
    string extra;
    check(!(proof >> extra) && proof.eof(), "trailing or malformed proof");
    cout << "Leaves with exact target lower bound " << optimal_bound_leaves << ", of which "
         << differing_leaves << " have a different OD cost vector" << endl;
    if (preserve)
        cout << "Under no-worsening constraint, exclusions due to harm " << rejected_for_harm
             << endl;
    cout << "ACCEPT minimum " << target << ", smallest leaf bound " << lowest << ", vertices "
         << nodes << ", leaf bounds " << cost_leaves << ", infeasible " << empty_nodes
         << ", max depth " << maxdepth << ", CPU s " << clock() / double(CLOCKS_PER_SEC) << endl;
}
