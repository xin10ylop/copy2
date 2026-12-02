#!/usr/bin/env python3
# recent.py (`sss recent [HOURS]`): what each running unit's wallet bought on the tape in the last HOURS (default 12), and
# whether our bots can buy coins priced in those tokens (Dec 2; the 8 new token units made no trade in 12 hours: 6 never saw a
# token-coin buy of their floor, 2 skipped "route: no anchor reaches <quote>"). A quote counts as REACHED when one of our
# units ever closed a trade of a coin priced in it (every /var/lib/rugsnipe-long*/closed.jsonl).
#   sudo /opt/rugsnipe/rvenv/bin/python -I recent.py /var/lib/rugsnipe-screen/sss [HOURS] [/var/lib/rugsnipe-tape] [/etc/rugsnipe] [WALLET ...]
import collections, datetime as dt, glob, gzip, json, os, subprocess, sys, time, tomllib

OUT = sys.argv[1]; H = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0
TAPE = sys.argv[3] if len(sys.argv) > 3 else "/var/lib/rugsnipe-tape"; ETC = sys.argv[4] if len(sys.argv) > 4 else "/etc/rugsnipe"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
pr = json.load(open(os.path.join(OUT, "prices.json"))); su = (pr.get(WSOL) or {}).get("usdPrice"); RATE = {SOLQ: 1.0}
for q, v in pr.items():
    if su and v and v.get("usdPrice") and v.get("decimals") is not None: RATE[q] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
U = {}; reached = collections.Counter()
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    try:
        for l in open(os.path.join(cf.get("state_dir", ""), "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            if not p.get("paper") and p.get("quote_mint"): reached[p["quote_mint"]] += 1
    except OSError: pass
    if cf.get("copy_wallet") and (os.environ.get("ALL_UNITS") or subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0):
        U[cf["copy_wallet"]] = (n, float(cf.get("min_sol", 0.5)), bool(cf.get("copy_sol_coins", False)), bool(cf.get("copy_token_coins", True)))
reached[SOLQ] += 1; reached[WSOL] += 1
# (Dec 2: the new-unit checklist; `sss recent H WALLET ...` checks candidates as a token-coin unit of 0.5+ SOL would copy them,
# with their fast sales in the window: coins sold out within 10 s of the buy)
for w in sys.argv[5:] if len(sys.argv) > 5 else []:   # (WALLET:all = its SOL coins too)
    w, _, k = w.partition(":")
    if w not in U: U[w] = ("cand-all" if k == "all" else "cand", 0.5, k == "all", True)


def field(l, key):
    a = l.find(key)
    if a < 0: return None
    a = l.find('"', a + len(key))
    return None if a < 0 else l[a + 1:l.find('"', a + 1)]


since = time.time() - H * 3600
B = collections.defaultdict(list)   # wallet -> (ts, mint, quote, SOL value or None)
seen = set(); POS = {}   # (wallet, coin) -> its first buy in the window, tokens bought, tokens sold, its last sale
for f in sorted(glob.glob(os.path.join(TAPE, "tape_*.jsonl*"))):
    try: h = dt.datetime.strptime(os.path.basename(f).split("_")[1], "%Y%m%d%H").replace(tzinfo=dt.timezone.utc).timestamp()
    except Exception: continue
    if h + 3600 < since: continue
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                u = field(l, '"user":')
                if u not in U: continue
                try: r = json.loads(l)
                except Exception: continue
                if r.get("k") != "t" or r["ts"] < since: continue
                p_ = POS.setdefault((u, r["mint"]), [None, 0.0, 0.0, None])
                if r.get("is_buy"):
                    if p_[0] is None: p_[0] = r["ts"]
                    p_[1] += float(r.get("tok") or 0)
                elif p_[0] is not None: p_[2] += float(r.get("tok") or 0); p_[3] = r["ts"]
                if not r.get("is_buy") or (u, r["mint"]) in seen: continue
                seen.add((u, r["mint"])); q = r.get("quote_mint"); rt = RATE.get(q)
                B[u].append((r["ts"], r["mint"], q, (r.get("quote_amount") or 0) * rt / 1e9 if rt else None))
    except (EOFError, OSError): pass
print(f"the last {H:g} h on the tape: each running unit's wallet, its first buys of a coin; its slice = its unit's floor and coin "
      f"kind; reached = a quote token one of our units has traded through before")
print(f"   {'unit':10s} {'wallet':8s} | {'coins':>5s} {'SOL c.':>6s} {'token c.':>8s} | {'in its slice':>12s} {'reached':>7s} | {'fast':>4s} {'hold s':>6s} | "
      "last buy (UTC) | its slice's quote tokens (buys, reached?)")


def fast_hold(u):
    hs = [p[3] - p[0] for (w, _), p in POS.items() if w == u and p[0] is not None and p[3] is not None and p[2] >= 0.95 * p[1] > 0]
    hs.sort(); return (sum(1 for x in hs if x <= 10) / len(hs) if hs else float("nan")), (hs[len(hs) // 2] if hs else float("nan"))
for u, (n, fl, cs, ct) in sorted(U.items(), key=lambda kv: kv[1][0]):
    xs = B.get(u, []); sol = [x for x in xs if x[2] == SOLQ]; tok = [x for x in xs if x[2] != SOLQ]
    sl = [x for x in xs if ((x[2] == SOLQ and cs) or (x[2] != SOLQ and ct)) and (x[3] is None or x[3] >= fl - 1e-9)]
    rch = [x for x in sl if reached[x[2]] > 0]; qs = collections.Counter(x[2] for x in sl)
    last = dt.datetime.fromtimestamp(max(x[0] for x in xs), dt.timezone.utc).strftime("%m-%d %H:%M") if xs else "-"
    fs, hm = fast_hold(u)
    print(f"   {n:10s} {u[:8]} | {len(xs):5d} {len(sol):6d} {len(tok):8d} | {len(sl):12d} {len(rch):7d} | {fs:4.0%} {hm:6.0f} | {last:14s} | "
          + ", ".join(f"{q[:8]} {k}{'' if reached[q] else ' NO'}" for q, k in qs.most_common(6)))
