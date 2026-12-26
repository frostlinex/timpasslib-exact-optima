// Replay each prefix from scratch. No incumbent updates or cached prices.
// Each choice ranges over every integer unless --compare-core is requested.
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
using count_t = long long;

struct Block {
    int a, b, type;
    array<int,30> table;
    vector<int> sum;
};

struct Path {
    int extra;
    vector<int> pieces;
};

struct Group {
    int weight, special;
    vector<Path> routes;
};

struct Stage {
    int radix, left, right;
    vector<Block> blocks;
    vector<Group> groups;
    vector<int> value;
    count_t visit=0, pass=0;
};

int rd() { int x; cin >> x; assert(cin); return x; }
vector<int> listOf(int ceiling) {
    vector<int> z(rd());
    for(int &x:z) {x=rd(); assert(0<x && x<ceiling);}
    return z;
}

vector<Stage> stages;
vector<int> phase, leftPart;
bool vertices;

void go(int i) {
    Stage& s = stages[i];
    auto& value=s.value;
    for(int q=0;q<s.radix;++q) {
        phase[i]=q;
        int delayed= s.left<0 ? 0 : (phase[s.right]+90-phase[s.left]-52)%30;
        for(int d=0;d<=delayed;++d) {
            if(vertices && d!=0 && d!=delayed) continue;
            ++s.visit;
            if(s.left>=0) leftPart[s.left]=d;
            for(int j=1;j<int(s.blocks.size());++j) {
                const Block& b=s.blocks[j];
                int r=b.table[(30+phase[b.b]-phase[b.a])%30];
                if(b.type==1) r=leftPart[b.a];
                if(b.type==-1) r-=leftPart[b.a];
                if(b.type==2) {
                    int low=0;
                    for(int k:b.sum) low+=value[k];
                    while(r<low) r+=30;
                }
                assert(r>=0);
                value[j]=r;
            }
            count_t raw=0, modified=0;
            for(const Group& g:s.groups) {
                int best=30;
                for(const Path& p:g.routes) {
                    int z=p.extra;
                    for(int e:p.pieces) z+=value[e];
                    best=min(best,z);
                    if(!best) break;
                }
                raw+=count_t(g.weight)*best;
                modified+=count_t(28*g.weight+2351*g.special)*best;
                if(raw>9777 && modified>339584) break;
            }
            if(raw>9777 && modified>339584) continue;
            ++s.pass;
            if(i+1<int(stages.size())) go(i+1);
            else {
                cout<<raw<<' '<<modified;
                for(int v:phase) cout<<' '<<v;
                for(int v:leftPart) if(v>=0) cout<<' '<<v;
                cout<<'\n';
            }
        }
    }
}

int main(int argc,char**argv) {
    vertices = argc>1 && string(argv[1])=="--compare-core";
    int n=rd();
    assert(n==26);
    phase.resize(n);
    leftPart.assign(n,-1);
    stages.resize(n);
    int splits=0;
    for(int i=0;i<n;++i) {
        Stage& s=stages[i];
        s.radix=rd(); s.left=rd(); s.right=rd();
        assert(s.radix==(i==0?1:i<24?30:10));
        if(s.left>=0) {
            assert(max(s.left,s.right)==i && s.right>=0);
            ++splits;
        }
        int m=rd(), h=rd();
        s.blocks.resize(m+1);
        s.value.resize(m+1);
        for(int j=1;j<=m;++j) {
            Block& b=s.blocks[j];
            b.a=rd(); b.b=rd(); b.type=rd();
            assert(min(b.a,b.b)>=0 && max(b.a,b.b)<=i);
            assert(-1<=b.type && b.type<=2);
            for(int &v:b.table) {v=rd(); assert(v>=0 && v<30);}
            b.sum=listOf(j);
        }
        s.groups.resize(h);
        for(auto& g:s.groups) {
            g.weight=rd(); g.special=rd();
            assert(g.weight>0 && g.weight<=63323 && (g.special==0 || g.special==1));
            g.routes.resize(rd());
            assert(!g.routes.empty());
            for(Path& p:g.routes) {
                p.extra=rd(); assert(p.extra>=0 && p.extra<30);
                p.pieces=listOf(m+1);
            }
        }
    }
    assert(splits==2);
    if(vertices) {stages.resize(24); phase.resize(24);}
    go(0);
    count_t total=0;
    for(int i=0;i<n;++i) {
        total+=stages[i].visit;
        cerr<<i+1<<" visited "<<stages[i].visit<<" kept "<<stages[i].pass<<'\n';
    }
    cerr<<"Total tested "<<total<<'\n';
}
