// Random operations on many objects of objects.fdg, each in a memory of its own, on several threads, against a model:
// host SEED STEPS THREADS. An object goes from thread to thread; a callback works on another object, or on the usual memory.
#include "objects.h"
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <memory>
#include <mutex>
#include <random>
#include <string>
#include <thread>
#include <vector>
using std::string; using std::vector; typedef int64_t L;
struct Spot { double x; int n; };
struct Unit { string name; Spot at; vector<int> path; std::shared_ptr<Unit> boss; };
typedef std::shared_ptr<Unit> U;
template <class K, class T> struct Map { // in the order of insertion
    vector<std::pair<K, T>> v;
    T *get(const K &k) { for (auto &e : v) if (e.first == k) return &e.second; return nullptr; }
    void set(const K &k, T t) { if (T *p = get(k)) *p = t; else v.push_back({k, t}); }
};
static std::atomic<int> bad{0}, calls{0}, errors{0};
#define CHECK(x) do { if (!(x)) { if (bad++ < 10) fprintf(stderr, "line %d: %s\n", __LINE__, #x); } } while (0)
struct Obj {
    fl_memory *m = nullptr; fl_fn_int_int__long f; std::mutex mu;
    vector<U> units; Map<string, U> by; Map<int, Spot> spots; Map<int, vector<int>> rows; int goal = 0; int gn = 0; U gu; string log; L total = 0;
    int answer = 0; Obj *other = nullptr; int depth = 0;
    static L sum(const vector<int> &v) { L s = 0; for (int x : v) s += x; return s; }
    U unit(int n) { auto u = std::make_shared<Unit>(); u->name = "u" + std::to_string(n); u->at = {n * 0.5, n}; for (int i = 0; i < n % 6; i++) u->path.push_back(i * n); if (units.size()) u->boss = units[n % units.size()]; return u; }
    L hash() {
        L h = total + (L)log.size(); const L P = 1000000007;
        for (auto &u : units) { h = (h * 31 + u->at.n + (L)u->name.size() * 7 + sum(u->path) + (L)(u->at.x * 2)) % P; if (u->boss) h = (h * 31 + u->boss->at.n) % P; }
        for (auto &s : spots.v) h = (h * 31 + s.first + s.second.n + (L)s.second.x) % P;
        for (auto &r : rows.v) h = (h * 31 + r.first + sum(r.second)) % P;
        return h + (goal == 0 ? 1 : goal == 1 ? gn : goal == 2 ? (L)(4 + std::to_string(gn).size()) * 3 : gu->at.n * 5);
    }
    L work(int what, int n, bool &fails) {
        fails = false;
        switch (what) {
        case 0: { U u = unit(n); units.push_back(u); by.set(u->name, u); return units.size(); }
        case 1: { if (units.empty()) return -1; U u = units[n % units.size()]; units.erase(units.begin() + n % units.size()); return u->at.n + (L)u->path.size() * 1000; }
        case 2: { Spot s{(double)n, n}; Map<int, Spot> m; m.set(n, {1.0, n}); m.set(n + 1, s); spots = m; return 2; }
        case 3: { vector<int> r; for (int i = 0; i < n % 50; i++) r.push_back(i + n); rows.set(n % 9, r); return sum(r); }
        case 4: goal = n % 4; gn = n; if (goal == 3) { if (units.empty()) goal = 0; else gu = units[n % units.size()]; } return n % 4;
        case 5: log += std::to_string(n) + ";"; if (log.size() > 500) log = log.substr(400); return log.size();
        case 7: for (auto &u : units) { for (int &x : u->path) x = (x + n) % 1000; u->at.x += 1; u->name = u->name.substr(0, 5) + "+"; } return units.size();
        case 8: total += n; units.push_back(unit(n)); fails = true; return 0;
        case 9: { vector<U> k; for (auto &u : units) if (u->at.n % 3 != n % 3) k.push_back(u); units = k; by.v.clear(); for (auto &u : units) by.set(u->name, u); return by.v.size(); }
        }
        return hash();
    }
};
static thread_local std::mt19937 rnd; static int R(int n) { return (int)(rnd() % n); }
static void op(Obj *o, int what, int n);
static int32_t ask(void *ctx, int32_t n) { // in the middle of an operation of ctx
    Obj *o = (Obj *)ctx; Obj *b = o->other;
    if (b && o->depth < 3) { b->depth = o->depth + 1; int w = R(10); op(b, w == 6 ? 10 : w, n % 100); }
    else { fl_memory *before = objects_memory_use(nullptr); string want = "label " + std::to_string(n); fl_str s = label(n); CHECK(string(s.ptr, s.len) == want); objects_memory_use(before); }
    CHECK(objects_memory_free(o->m) == 0); // it is in use
    return o->answer = n * 2 + 1;
}
static void op(Obj *o, int what, int n) {
    bool fails; fl_memory *before = objects_memory_use(o->m);
    L got = o->f.fn(o->f.ctx, what, n); const char *e = objects_error(); bool err = e != nullptr; calls++;
    objects_memory_use(before);
    if (what == 6) { CHECK(!err && got == n * 2 + 1); return; }
    L want = o->work(what, n, fails);
    CHECK(err == fails); if (fails) { errors++; CHECK(!e || string(e).find("FDG1001") != string::npos); return; }
    if (got != want) fprintf(stderr, "op %d %d: %lld, not %lld\n", what, n, (long long)got, (long long)want);
    CHECK(got == want);
}
static void start(Obj *o) {
    o->m = objects_memory_new(R(3) * 5000); fl_memory *b = objects_memory_use(o->m);
    o->f = object_open(fl_fn_int__int{ask, o}); objects_memory_use(b);
}
int main(int n, char **v) {
    int seed = atoi(v[1]), steps = atoi(v[2]), threads = atoi(v[3]); (void)n;
    const int N = 12; vector<std::unique_ptr<Obj>> obj(N); vector<std::mutex> locks(N); std::atomic<int> freed{0};
    vector<std::thread> ts;
    for (int t = 0; t < threads; t++) ts.emplace_back([&, t] {
        rnd.seed(seed * 100 + t);
        for (int i = 0; i < steps; i++) {
            int a = R(N), b = R(N); if (a == b) continue; if (a > b) std::swap(a, b);
            std::scoped_lock l(locks[a], locks[b]);
            if (R(2)) std::swap(a, b);
            if (!obj[a]) { obj[a].reset(new Obj); start(obj[a].get()); }
            Obj *o = obj[a].get(); o->other = obj[b] && R(3) ? obj[b].get() : nullptr; o->depth = 0; if (obj[b]) obj[b]->other = nullptr;
            for (int k = R(8); k >= 0; k--) op(o, R(11), R(1000));
            op(o, 10, 0);
            if (R(12) == 0) { CHECK(objects_memory_free(o->m) == 1); obj[a].reset(); freed++; }
            if (R(5) == 0) { fl_str s = label(i); CHECK(string(s.ptr, s.len) == "label " + std::to_string(i)); }
        }
        objects_thread_end();
    });
    for (auto &t : ts) t.join();
    for (auto &o : obj) if (o) CHECK(objects_memory_free(o->m) == 1);
    objects_thread_end();
    printf("%d calls, %d errors in them, %d memories freed, %d wrong\n", calls.load(), errors.load(), freed.load(), bad.load());
    return bad != 0;
}
