# Sum the replay's buyable copies by unit and day: python3 -I sumunits.py POOLS_JSON STAKE PICKLE [PICKLE ...]
import pickle, json, collections, datetime as dt, itertools, sys
POOLS = json.load(open(sys.argv[1])); ST = float(sys.argv[2])
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"; HELD = {"3NZ9JMVB", "ANTBTZQ1", "SPCXxcqX", "Xsc9qvGR", "he1iusmf"}
GRID = list(itertools.product(range(4), range(3), range(2), range(2), range(2), range(2))); QQQ = GRID.index((2, 1, 1, 1, 1, 1)); P6 = GRID.index((3, 0, 0, 0, 0, 1))
units = {"CNQQuavw": ("p02", "all", 0.1, QQQ), "HYEMVaWY": ("p03", "all", 0.1, QQQ), "FkCXpYrp": ("p05", "all", 0.1, QQQ), "3SiQo8MJ": ("p06", "tok", 0.1, P6),
         "Ca1AgiyP": ("p07", "all", 0.1, QQQ), "EBkuFqMy": ("p08", "sol", 0.1, QQQ), "H9kuqGKN": ("qqq", "tok", 1.3, QQQ)}
route = lambda q: "SOL" if q in (SOLQ, WSOL) else "held" if q[:8] in HELD else ("pool" if POOLS.get(q) else "none")
R = collections.defaultdict(lambda: ([], collections.defaultdict(float)))
for f in sys.argv[3:]:
    for w, v in pickle.load(open(f, "rb")).items():
        u = units.get(w[:8])
        if not u: continue
        n, k, ms, pk = u
        for x in v:
            if (k != "all" and x[1] != (k == "tok")) or x[2] < ms - 1e-9 or route(x[4]) == "none": continue
            r = float(x[3][pk]) * ST; R[n][0].append(r); R[n][1][dt.datetime.fromtimestamp(x[0], dt.UTC).strftime("%m-%d")] += r
five = []; fd = collections.defaultdict(float)
for n in ("p02", "p03", "p05", "p06", "p07", "p08", "qqq"):
    v, d = R[n]; v = sorted(v)
    print(f"{n:5} {len(v):4} copies {sum(v):+7.2f} SOL  per copy {(sum(v) / len(v) / ST * 100 if v else 0):+6.1f}%  without best 1 {sum(v[:-1]):+7.2f}  won {sum(1 for x in v if x > 0):3} | " + " ".join(f"{a} {b:+.2f}" for a, b in sorted(d.items())))
    if n in ("p02", "p03", "p05", "p06", "p07"):
        five += v
        for a, b in d.items(): fd[a] += b
five.sort()
print(f"five (p02 p03 p05 p06 p07): {sum(five):+.2f} on {len(five)}, without best 2 {sum(five[:-2]):+.2f}, without best 5 {sum(five[:-5]):+.2f} | by day " + " ".join(f"{a} {b:+.2f}" for a, b in sorted(fd.items())))
