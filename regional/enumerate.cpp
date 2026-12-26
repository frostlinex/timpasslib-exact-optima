// Integer-only enumeration for the regional certificate. Data come from proof.py.
#ifdef NDEBUG
#error The certificate requires assertions.
#endif
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <vector>
using namespace std;

constexpr int P = 30, INF = 100000000;
constexpr array<int, 12> core{3, 360, 182, 16, 19, 175, 203, 210, 54, 57, 70, 339};
array<int, 413> phase{};
int target;
int mod(int x) { return (x + 3 * P) % P; }

struct Segment {
    int start, end;
    array<int, P> penalties;
    void read() {
        int distance;
        cin >> start >> end >> distance;
        for (int &p : penalties) cin >> p;
    }
    int value() const { return penalties[mod(phase[end] - phase[start])]; }
} east, west;

struct Alternative { int base, u, v, length; };
struct Term {
    int weight, cap;
    vector<Alternative> options;
    int value() const {
        int loss = cap;
        for (const auto &a : options)
            loss = min(loss, a.base + mod(phase[a.v] - phase[a.u] - a.length));
        return weight * loss;
    }
};
struct Table {
    vector<Term> terms;
    void read() {
        int n;
        cin >> n;
        terms.resize(n);
        for (Term &t : terms) {
            int k;
            cin >> t.weight >> t.cap >> k;
            t.options.resize(k);
            for (Alternative &a : t.options) cin >> a.base >> a.u >> a.v >> a.length;
        }
    }
    int cost() const {
        int total = 0;
        for (const auto &t : terms) total += t.value();
        return total;
    }
} coreTable, dep16, arr16, arr18, dep12, arr19;

struct Required {
    int weight, anchor, offset;
    void read() { cin >> weight >> anchor >> offset; }
    int time() const { return mod(phase[anchor] + offset); }
};
array<Required, 3> arriving, departing;
int weight10, weight13;
int candidates = 0, afterFirstPass = 0, afterCorridor = 0, survivors = 0;
array<long long, core.size()> counts{};

// Any strictly improving solution must spend less than 'budget' on these
// disjoint additional OD groups. Return a lower bound indexed by event 318.
array<int, P> toward12(int budget) {
    array<int, P> bound;
    bound.fill(INF);
    for (int j = 0; j < P; ++j) for (int k = 0; k < P; ++k) {
        phase[245] = j;
        phase[325] = k;
        int first = dep16.cost();
        if (first >= budget) continue;
        for (int a = 1; a <= 3; ++a) for (int b = 1; b <= 3; ++b) {
            phase[244] = mod(j - a);
            phase[324] = mod(k - b);
            int second = first + arr16.cost();
            if (second >= budget) continue;
            for (int c = 4; c <= 16; ++c) for (int d = 4; d <= 16; ++d) {
                phase[240] = mod(phase[244] - c);
                phase[320] = mod(phase[324] - d);
                int third = second + arr18.cost();
                if (third >= budget) continue;
                for (int e = 2; e <= 8; ++e) {
                    int r = mod(phase[320] - e);
                    bound[r] = min(bound[r], third);
                }
            }
        }
    }
    return bound;
}

bool containsAll(const array<Required, 3> &rules, int a, int b, int c, int d = -1) {
    for (Required rule : rules) {
        int t = rule.time();
        if (t != a && t != b && t != c && t != d) return false;
    }
    return true;
}

// For each possible event 318, find the departures at event 275 consistent
// with all forced arrival and departure phases at stop 19.
array<bool, P> possibleDepartures(int r) {
    array<bool, P> ok{};
    for (int s = 0; s < P; ++s) for (int t = 0; t < P; ++t) {
        if (!containsAll(arriving, r, s, t)) continue;
        for (int a = 1; a <= 3; ++a) for (int b = 1; b <= 3; ++b)
        for (int c = 1; c <= 3; ++c) for (int u = 0; u < P; ++u)
            if (containsAll(departing, u, mod(s + a), mod(t + b), mod(phase[182] + c)))
                ok[u] = true;
    }
    return ok;
}

// A zero-loss 13->21 path needs the drive at position p to be at minimum
// duration and to depart exactly 1+2p after event 54. The train's available
// extra time before/after that drive is at most 6p and 18-6p, respectively.
bool covers(int start, int slack, int p) {
    int before = mod(phase[54] + 1 - start);
    int after = slack - before;
    return before <= 6 * p && after >= 0 && after <= 18 - 6 * p;
}

int toward19(const array<bool, P> &ok) {
    int best = INF;
    for (int j = 0; j < P; ++j) for (int k = 0; k < P; ++k) {
        int costJ = mod(j - phase[16] - 3), costK = mod(k - phase[16] - 3);
        if (min(costJ, costK) >= 2) continue;
        for (int a = 0; a <= 22; ++a) {
            phase[274] = mod(j + 7 + a);
            bool possible = false;
            for (int wait = 1; wait <= 3; ++wait)
                possible |= ok[mod(phase[274] + wait)];
            if (!possible) continue;
            for (int b = 0; b <= 22; ++b) {
                phase[306] = mod(k + 7 + b);
                int first = min({2, costJ + max(0, a - 18), costK + max(0, b - 18)});
                int cost = first * weight10 + arr19.cost();
                if (cost >= best) continue;
                bool valid = true;
                for (int p = 0; p <= 3; ++p)
                    valid &= covers(j, a, p) || covers(k, b, p);
                if (valid) best = cost;
            }
        }
    }
    return best;
}

void secondary(int cost) {
    ++candidates;
    int weak = INF;
    for (int j = 0; j < P; ++j) for (int k = 0; k < P; ++k) {
        phase[267] = j;
        phase[299] = k;
        weak = min(weak, dep12.cost());
    }
    if (cost + weak >= target) return;
    ++afterFirstPass;
    auto profile = toward12(target - cost - weak);
    int lower = *min_element(profile.begin(), profile.end());
    if (cost + weak + lower >= target) return;
    ++afterCorridor;

    // Discard 'weak' now. Some of those OD pairs are reused by the last test.
    int left = target - cost - lower;
    assert(left <= weight13 && left <= 2 * weight10);
    for (Required rule : arriving) assert(left <= rule.weight);
    for (Required rule : departing) assert(left <= rule.weight);
    int best = INF;
    for (int r = 0; r < P; ++r) {
        if (cost + weak + profile[r] >= target) continue;
        auto ok = possibleDepartures(r);
        if (none_of(ok.begin(), ok.end(), [](bool b) { return b; })) continue;
        best = min(best, profile[r] + toward19(ok));
    }
    cout << "Core";
    for (int u : core) cout << " " << phase[u];
    cout << " | core " << cost << " | corridor " << lower << " | remaining " << left << " | ";
    if (best >= INF) cout << "incompatible";
    else cout << "exclusion total " << cost + best;
    cout << "\n";
    if (cost + best < target) ++survivors;
}

// At a partial assignment, use zero additional residue for any alternative
// with an unassigned endpoint. A finished term is carried down exactly once.
array<Table, core.size()> finished, partial;
void compileTables() {
    array<int, 413> depth;
    depth.fill(-1);
    for (int i = 0; i < int(core.size()); ++i) depth[core[i]] = i;
    for (const Term &t : coreTable.terms) {
        for (int i = 1; i < int(core.size()); ++i) {
            Term current{t.weight, t.cap, {}};
            bool complete = true;
            for (Alternative a : t.options) {
                assert(depth[a.u] >= 0 && depth[a.v] >= 0);
                if (max(depth[a.u], depth[a.v]) <= i) current.options.push_back(a);
                else {
                    current.cap = min(current.cap, a.base);
                    complete = false;
                }
            }
            if (complete) {
                finished[i].terms.push_back(current);
                break;
            }
            if (current.cap > 0) partial[i].terms.push_back(current);
        }
    }
}

void search(int i, int permanent) {
    int event = core[i];
    for (int t = 0; t < P; ++t) {
        phase[event] = t;
        int subtotal = permanent;
        if (event == east.end) subtotal += east.value();
        if (event == west.end) subtotal += west.value();
        if (subtotal >= target) continue;
        subtotal += finished[i].cost();
        if (subtotal >= target || subtotal + partial[i].cost() >= target) continue;
        ++counts[i];
        if (i + 1 == int(core.size())) secondary(subtotal);
        else search(i + 1, subtotal);
    }
}

int main() {
    cin.exceptions(ios::failbit | ios::badbit);
    cin >> target;
    east.read();
    west.read();
    assert(east.start == 3 && east.end == 16 && west.start == 57 && west.end == 70);
    for (Table *table : {&coreTable, &dep16, &arr16, &arr18, &dep12, &arr19}) table->read();
    for (Required &rule : arriving) rule.read();
    for (Required &rule : departing) rule.read();
    cin >> weight10 >> weight13;
    compileTables();
    phase[core[0]] = 0;
    search(1, 0);
    cout << "Surviving partial assignments";
    for (int i = 1; i < int(core.size()); ++i) cout << " " << counts[i];
    cout << "\nCore candidates " << candidates << ", first filter " << afterFirstPass
         << ", corridor filter " << afterCorridor << ", strictly improving survivors "
         << survivors << "\n";
    return survivors ? 1 : 0;
}
