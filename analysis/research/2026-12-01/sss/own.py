#!/usr/bin/env python3
# own.py (`sss own`): what do the wallets we copy make THEMSELVES? (Dec 1 night; the owner: "how much they make on their own?")
# Every running unit's wallet, its own trades on the box's tape (pump curve trades only: a sale after its coin left the curve
# is not on the tape, so such a coin counts as still held), SOL-valued at the last sss's prices (prices.json). Per wallet, over
# the whole tape: its coins, its SOL put in, its realized result on the coins it sold (its sale against the cost of the tokens
# it sold), split by coin kind (token-priced / SOL-priced), and a day's average.
#   sudo /opt/rugsnipe/rvenv/bin/python -I own.py /var/lib/rugsnipe-screen/sss [/var/lib/rugsnipe-tape] [/etc/rugsnipe]
import collections, glob, gzip, json, os, subprocess, sys, tomllib

OUT = sys.argv[1]; TAPE = sys.argv[2] if len(sys.argv) > 2 else "/var/lib/rugsnipe-tape"
ETC = sys.argv[3] if len(sys.argv) > 3 else "/etc/rugsnipe"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
pr = json.load(open(os.path.join(OUT, "prices.json")))
su = (pr.get(WSOL) or {}).get("usdPrice")
RATE = {SOLQ: 1.0}
for q, v in pr.items():
    if su and v and v.get("usdPrice") and v.get("decimals") is not None: RATE[q] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
W = {}
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    if cf.get("copy_wallet") and (os.environ.get("ALL_UNITS") or subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0):
        W[cf["copy_wallet"]] = n


def field(l, key):
    a = l.find(key)
    if a < 0: return None
    a = l.find('"', a + len(key))
    return None if a < 0 else l[a + 1:l.find('"', a + 1)]


pos = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])   # (wallet, coin) -> SOL in, SOL out, tokens in, tokens out
kind = {}; buys = collections.defaultdict(list); unpriced = collections.Counter(); t0 = t1 = None
print(f"reading the tape for {len(W)} running units' wallets (a few minutes)", flush=True)
for f in sorted(glob.glob(os.path.join(TAPE, "tape_*.jsonl*"))):
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                u = field(l, '"user":')
                if u not in W: continue
                try: r = json.loads(l)
                except Exception: continue
                if r.get("k") != "t": continue
                t = r["ts"]; t0 = t if t0 is None else min(t0, t); t1 = t if t1 is None else max(t1, t)
                q = r.get("quote_mint"); rate = RATE.get(q)
                if rate is None: unpriced[u] += 1; continue
                m = r["mint"]; kind[m] = q == SOLQ; v = (r.get("quote_amount") or 0) * rate / 1e9; p = pos[(u, m)]
                if r["is_buy"]: p[0] += v; p[2] += r.get("tok") or 0; buys[u].append(v)
                else: p[1] += v; p[3] += r.get("tok") or 0
    except (EOFError, OSError): pass
if t0 is None: print("none of their trades on the tape"); sys.exit(0)
days = max(1e-9, (t1 - t0) / 86400)
print(f"the tape {days:.1f} days; their own trades on the pump curve, SOL; realized = its sales against the cost of the tokens sold")
print(f"   {'unit':10s} {'wallet':8s} | {'coins':>5s} {'SOL in':>8s} {'median buy':>10s} | {'realized':>9s} {'a day':>7s} {'won':>9s} | "
      f"{'token coins':>11s} {'SOL coins':>10s} | not priced")
rows = []
for u, n in W.items():
    tot = [0.0, 0, 0, 0.0]; byk = {True: 0.0, False: 0.0}
    for (w, m), (si, so, ti, to) in pos.items():
        if w != u: continue
        tot[3] += si
        if ti > 0 and to > 0:
            pnl = so - si * min(1.0, to / ti); tot[0] += pnl; tot[1] += 1; tot[2] += pnl > 0; byk[kind.get(m, True)] += pnl
    coins = sum(1 for (w, _) in pos if w == u); b = sorted(buys[u]); med = b[len(b) // 2] if b else 0.0
    rows.append((tot[0], n, u, coins, tot[3], med, tot[1], tot[2], byk))
for pnl, n, u, coins, sin, med, sold, won, byk in sorted(rows, key=lambda r: -r[0]):
    print(f"   {n:10s} {u[:8]} | {coins:5d} {sin:8.1f} {med:10.2f} | {pnl:+9.2f} {pnl / days:+7.2f} {won:4d} of {sold:<4d}| "
          f"{byk[False]:+11.2f} {byk[True]:+10.2f} | {unpriced[u]}")
