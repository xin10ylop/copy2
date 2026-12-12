# The plan by day: qqq and p03 at a stake, only the copies the shared wallet could buy with HELD floats.
# python3 -I plan.py POOLS STAKE HELD(comma, first 8) PICKLE [PICKLE ...]
import pickle, json, collections, datetime as dt, itertools, sys
POOLS = json.load(open(sys.argv[1])); ST = float(sys.argv[2]); HELD = set(sys.argv[3].split(","))
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
GRID = list(itertools.product(range(4), range(3), range(2), range(2), range(2), range(2))); QQQ = GRID.index((2, 1, 1, 1, 1, 1))
units = {"HYEMVaWY": ("p03", "all", 0.1), "H9kuqGKN": ("qqq", "tok", 1.3)}
route = lambda q: "SOL" if q in (SOLQ, WSOL) else "held" if q[:8] in HELD else ("pool" if POOLS.get(q) else "none")
R = collections.defaultdict(list)
for f in sys.argv[4:]:
    for w, v in pickle.load(open(f, "rb")).items():
        u = units.get(w[:8])
        if not u: continue
        n, k, ms = u
        for x in v:
            if (k != "all" and x[1] != (k == "tok")) or x[2] < ms - 1e-9 or route(x[4]) == "none": continue
            R[n].append((x[0], float(x[3][QQQ]) * ST, route(x[4])))
def show(n, rows):
    rows.sort(); d = collections.defaultdict(float); eq = lo = 0.0
    for t, r, _ in rows:
        d[dt.datetime.fromtimestamp(t, dt.UTC).strftime("%m-%d")] += r; eq += r; lo = min(lo, eq)
    v = sorted(r for _, r, _ in rows); days = sorted(d)
    by = collections.defaultdict(lambda: [0, 0.0])
    for _, r, k in rows: by[k][0] += 1; by[k][1] += r
    print(f"{n:5} {len(v):3} copies {sum(v):+6.2f} SOL, a day {sum(v) / 7:+.2f}, up {sum(1 for a in days if d[a] > 0)} of 7, lowest running total {lo:+.2f}, "
          f"without best 1 {sum(v[:-1]):+.2f}, best 2 {sum(v[:-2]):+.2f} | " + " ".join(f"{a} {d[a]:+.2f}" for a in days)
          + " | " + " ".join(f"{k} {c}={s:+.2f}" for k, (c, s) in sorted(by.items())))
for n in ("qqq", "p03"): show(n, list(R[n]))
show("both", R["qqq"] + R["p03"])
