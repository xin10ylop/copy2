#!/usr/bin/env python3
# itsspeed.py (Dec 4; the owner: "check if qqq ever sold after less than 5 or 10 seconds ... on all the live trades, where is
# the gap"): every unit's REAL closed copies (running and stopped), joined with the copied wallet's own trip on each coin
# (the unit's its2.json: what `status --chain` read from the chain; seconds from its first buy to its first sale, its % result),
# bucketed by how fast the WALLET sold. Per unit, and wallet 4 (qqq) against all the others together.
#   sudo /opt/rugsnipe/rvenv/bin/python -I itsspeed.py [/etc/rugsnipe]
# (fill the cache first: status --config X --chain --last 1000 for each unit; a coin the wallet still holds, or a trip with an
# unpriced token, is never cached and counts as "not read")
import collections, glob, json, os, sys, tomllib

ETC = sys.argv[1] if len(sys.argv) > 1 else "/etc/rugsnipe"
B = [(0, 5, "<5 s"), (5, 10, "5-10 s"), (10, 30, "10-30 s"), (30, 60, "30-60 s"), (60, 300, "60-300 s"), (300, 10 ** 9, "300+ s")]
NAMES = [b[2] for b in B] + ["not read"]
CMD = {}
try:   # (the check commands, from deploy/bin/rugsnipe-pnl's list: long-3xe -> rrr)
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../deploy/bin/rugsnipe-pnl")).read()
    for x in t.split('UNITS="', 1)[1].split('"', 1)[0].split():
        c, cmd, _ = x.split(":"); CMD[c] = cmd
except Exception: pass


def bucket(s):
    if s is None: return "not read"
    for lo, hi, n in B:
        if lo <= s < hi: return n


rows = collections.defaultdict(list)   # unit -> [(bucket, net SOL, stake SOL, its pct, our reason, our held s)]
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    n = os.path.basename(f)[:-5]
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    sd = cf.get("state_dir") or f"/var/lib/rugsnipe-{n}"
    try: its = json.load(open(os.path.join(sd, "its2.json")))
    except Exception: its = {}
    try: L = open(os.path.join(sd, "closed.jsonl")).read().splitlines()
    except OSError: continue
    for l in L:
        try: p = json.loads(l)
        except Exception: continue
        if p.get("paper") or p.get("leg") == "dip" or not p.get("closed_ms"): continue
        t = its.get(p["mint"]) or {}
        pct = (t["back"] - t["spent"]) / t["spent"] * 100 if t.get("spent") else None
        rows[n].append((bucket(t.get("sold_after_s") if t else None), p["net_lamports"] / 1e9, p["stake_lamports"] / 1e9, pct,
                        p.get("reason") or "?", (p["closed_ms"] - p["seen_ms"]) / 1000))


def line(lab, R):
    by = collections.defaultdict(list)
    for r in R: by[r[0]].append(r)
    out = f"   {lab:16s} {len(R):4d} {sum(r[1] for r in R):+8.3f} |"
    for b in NAMES:
        x = by.get(b, [])
        out += f" {len(x):3d} {sum(r[1] for r in x):+7.3f}" if x else f" {'':3s} {'':7s}"
    return out


print("EVERY UNIT'S REAL COPIES BY HOW FAST THE WALLET ITSELF SOLD (seconds from its first buy to its first sale, on chain);")
print("each cell = our copies of those coins, our net SOL on them (at the unit's stakes, as traded)")
print(f"   {'unit':16s} {'n':>4s} {'net SOL':>8s} |" + "".join(f" {b:>11s}" for b in NAMES))
units = sorted(rows, key=lambda n: (n != "long", n))
for n in units: print(line(f"{CMD.get(n, '')} {n}"[:16], rows[n]))
others = [r for n in units if n != "long" for r in rows[n]]
print(line("qqq (wallet 4)", rows.get("long", [])))
print(line("ALL THE OTHERS", others))
print("\nTHE SAME, AS A SHARE: of the copies whose wallet trip was read, how many coins the wallet sold within 5 / 10 / 30 s, and our "
      "% result a copy (net over stake) on those against the rest; the wallet's own average % on them")
print(f"   {'':16s} {'read':>5s} | {'<5 s':>5s} {'<10 s':>6s} {'<30 s':>6s} | {'ours <10 s':>10s} {'ours 10+ s':>10s} | {'its <10 s':>9s} {'its 10+ s':>9s}")


def share(lab, R):
    R = [r for r in R if r[0] != "not read"]
    if not R: return
    f5 = [r for r in R if r[0] == "<5 s"]; f10 = [r for r in R if r[0] in ("<5 s", "5-10 s")]
    f30 = [r for r in R if r[0] in ("<5 s", "5-10 s", "10-30 s")]; slow = [r for r in R if r[0] not in ("<5 s", "5-10 s")]
    pc = lambda X: f"{sum(r[1] for r in X) / max(1e-9, sum(r[2] for r in X)) * 100:+9.1f}%" if X else f"{'-':>10s}"
    ip = lambda X: (lambda v: f"{sum(v) / len(v):+8.1f}%" if v else f"{'-':>9s}")([r[3] for r in X if r[3] is not None])
    print(f"   {lab:16s} {len(R):5d} | {len(f5) / len(R):5.0%} {len(f10) / len(R):6.0%} {len(f30) / len(R):6.0%} | {pc(f10)} {pc(slow)} | {ip(f10)} {ip(slow)}")


for n in units: share(f"{CMD.get(n, '')} {n}"[:16], rows[n])
share("qqq (wallet 4)", rows.get("long", [])); share("ALL THE OTHERS", others)
q = [r for r in rows.get("long", []) if r[0] in ("<5 s", "5-10 s")]
if q:
    print(f"\nqqq's copies of coins wallet 4 sold within 10 s ({len(q)}): our exits " + ", ".join(
        f"{k} {v}" for k, v in collections.Counter(r[4] for r in q).most_common()) + f"; our hold median {sorted(r[5] for r in q)[len(q) // 2]:.0f} s")
