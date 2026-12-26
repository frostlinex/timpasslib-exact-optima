// Optional generator for the two partition trees. Scores used for ordering
// branches are approximate. Bounds and pruning are integer-only. replay.cpp
// checks the trees independently and never reads this program's reduced input.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <ctime>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
using Mask = uint16_t;
constexpr int full = 1023, N = 60, E = 400;
constexpr Mask bit(int d) { return 1u << ((d + 10) % 10); }
int ones(int d) { return __builtin_popcount(d); }
Mask addm[1024][1024], negm[1024], good[10][10];
int low[10][1024];
void init() {
    for (int i = 0; i <= full; ++i) {
        for (int s = 0; s < 10; ++s) {
            low[s][i] = 100000;
            for (int j = 0; j < 10; ++j)
                if (i & bit(j)) {
                    negm[i] |= bit(-j);
                    low[s][i] = min(low[s][i], (s + j) % 10);
                }
            for (int d = 0; d <= s; ++d)
                for (int a = 0; a < 10; ++a)
                    good[a][s] |= bit(d - a);
        }
        for (int j = 0; j <= full; ++j)
            for (int h = 0; h < 10; ++h)
                if (i & bit(h)) {
                    addm[i][j] |= ((j << h) | (j >> (10 - h))) & full;
                }
    }
}
int n, m, g, offset, ids[N];
struct Edge {
    int x, y, s, d;
};
Edge e[E];
struct Path {
    int c;
    vector<int> edges;
};
struct Group {
    int w;
    vector<Path> paths;
};
vector<Group> obj;
struct State {
    Mask a[N][N];
    bool update(int x, int y, Mask d, vector<pair<int, int>> &q) {
        d &= a[x][y];
        if (!d)
            return false;
        if (d == a[x][y])
            return true;
        a[x][y] = d;
        a[y][x] = negm[d];
        q.emplace_back(x, y);
        return true;
    }
    bool prop(vector<pair<int, int>> &q) {
        for (size_t i = 0; i < q.size(); ++i) {
            auto [x, y] = q[i];
            Mask b = a[x][y];
            for (int z = 0; z < n; ++z) {
                if (a[y][z] != full && !update(x, z, addm[b][a[y][z]], q))
                    return false;
                if (a[z][x] != full && !update(z, y, addm[a[z][x]][b], q))
                    return false;
            }
        }
        return true;
    }
    bool branch(int x, int y, int d) {
        vector<pair<int, int>> q;
        return update(x, y, d, q) && prop(q);
    }
};
long long nodes = 0, cut = 0, fail = 0, leaves = 0;
int best = 140850920;
bool protect = false, solve = false;
long long limit = 1000000;
ofstream proof;
// Select the most heavily used undecided slack on current cheapest paths.
// Divide by the square of the number of tied cheapest paths in the group.
int pick(const State &st, int &cost) {
    int lb[E] = {};
    double importance[E] = {};
    for (int j = 0; j < m; ++j) {
        auto [x, y, s, d] = e[j];
        lb[j] = low[s][st.a[x][y]];
    }
    cost = offset;
    for (auto &gr : obj) {
        int minc = 1e6, nt = 0, reference = 1000000;
        const Path *winners[256];
        for (auto &p : gr.paths) {
            int c = p.c, prior = p.c;
            for (int i : p.edges) {
                c += lb[i];
                prior += e[i].s;
            }
            reference = min(reference, prior);
            if (c < minc) {
                nt = 0;
                minc = c;
            }
            if (c == minc)
                winners[nt++] = &p;
        }
        if (protect && minc > reference) {
            cost = best;
            return -1;
        }
        cost += minc * gr.w;
        if (cost >= best)
            return -1;
        for (int k = 0; k < nt; ++k)
            for (int i : winners[k]->edges) {
                importance[i] += 1. * gr.w / (nt * nt);
            }
    }
    double rank = -1;
    int arg = -1;
    for (int i = 0; i < m; ++i) {
        auto [x, y, s, d] = e[i];
        int v = ones(st.a[x][y]);
        if (v <= 1)
            continue;
        if (importance[i] <= 0)
            continue;
        double sc = importance[i];
        if (sc > rank) {
            rank = sc;
            arg = i;
        }
    }
    if (arg == -1)
        for (int i = 0; i < m; ++i)
            if (ones(st.a[e[i].x][e[i].y]) > 1)
                return i;
    return arg;
}
void dfs(const State &st, int depth) {
    if (nodes >= limit)
        throw runtime_error("node cap");
    ++nodes;
    int c;
    int b = pick(st, c);
    if (nodes < 20 || nodes % 100000 == 0)
        cerr << "nodes " << nodes << " LB " << c << " depth " << depth << " inc " << best
             << " fail " << fail << " time " << clock() / double(CLOCKS_PER_SEC) << "\n";
    if (c >= best) {
        cut++;
        if (!solve)
            proof << "L\n";
        return;
    }
    if (b < 0) {
        if (!solve)
            throw runtime_error("better candidate found");
        ++leaves;
        best = c;
        cerr << "improved " << c << "\n";
        ofstream f("winner.txt");
        for (int i = 0; i < n; ++i)
            f << ids[i] << " " << low[0][st.a[0][i]] << "\n";
        return;
    }
    auto [x, y, s, d] = e[b];
    int preferred = bit(low[s][st.a[x][y]] - s);
    if (!solve)
        proof << ids[x] << " " << ids[y] << " " << __builtin_ctz(preferred) << "\n";
    for (int val : {preferred, full ^ preferred}) {
        State child = st;
        if (child.branch(x, y, val))
            dfs(child, depth + 1);
        else {
            fail++;
            if (!solve)
                proof << "X\n";
        }
    }
}
int main(int argc, char **argv) {
    init();
    if (argc != 2)
        throw runtime_error("usage: search solve|prove|protect < reduced.txt");
    string mode(argv[1]);
    if (mode == "solve")
        solve = true;
    else if (mode == "prove") {
        best = 140833625;
        proof.open("trace.txt");
    } else if (mode == "protect") {
        protect = true;
        proof.open("trace-protect.txt");
    } else
        throw runtime_error("unknown mode");
    cin >> n >> m >> g >> offset;
    if (n != 59 || m != 398 || g != 185 || offset != 139892927)
        throw runtime_error("wrong reduced input");
    for (int i = 0; i < n; i++)
        cin >> ids[i];
    State s;
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            s.a[i][j] = i == j ? 1 : full;
    vector<pair<int, int>> q;
    for (int i = 0; i < m; i++) {
        auto &a = e[i];
        cin >> a.x >> a.y >> a.s >> a.d;
        if (!s.update(a.x, a.y, good[a.s][a.d], q))
            abort();
    }
    if (!s.prop(q))
        abort();
    for (int i = 0; i < g; ++i) {
        int k, w;
        cin >> w >> k;
        if (k < 1 || k > 256)
            throw runtime_error("wrong path count");
        Group group{w, {}};
        while (k--) {
            int c, length;
            cin >> c >> length;
            Path p{c, {}};
            while (length--) {
                int id;
                cin >> id;
                p.edges.push_back(id);
            }
            group.paths.push_back(p);
        }
        obj.push_back(group);
    }
    dfs(s, 0);
    cerr << "done nodes " << nodes << " bound cuts " << cut << " fail " << fail << " leaves "
         << leaves << " inc " << best << " time " << clock() / double(CLOCKS_PER_SEC) << " cap "
         << limit << "\n";
}
