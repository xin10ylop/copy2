#!/usr/bin/env python3
# buys.py (Dec 4; the owner: "we need to know what makes qqq different, like his buys and his coins, after how much time he buys after
# a coin was released and born, compared to the rest, at what market cap"). One pass over the tape. For every wallet one of our units
# copies or copied (running and stopped, each in its unit's slice: its floor and coin kinds, the first such buy of each coin):
#   WHEN AND WHAT: the coin's age at its buy (seconds from the coin's create event on the tape), the market cap after its buy (SOL;
#     price x the curve's 1,000,000,000 tokens), its buy in SOL, how many buys the coin had before its own, coins it created itself;
#   WHAT FOLLOWED: the coin's highest price in the 30 min after its buy over the price its buy left, the wallet's own result on the
#     coin (its sales against its buys on the curve, SOL; only coins it sold out of on the curve), how fast it first sold;
# and the unit's live result (its closed.jsonl). Wallet 4 (qqq) against the rest.
#   sudo /opt/rugsnipe/rvenv/bin/python -I buys.py /var/lib/rugsnipe-tape /etc/rugsnipe [PRICES_JSON]
import collections, glob, gzip, json, os, statistics as stt, sys, time, tomllib

TAPE, ETC = sys.argv[1], sys.argv[2]; PJ = sys.argv[3] if len(sys.argv) > 3 else "/var/lib/rugsnipe-screen/sss/prices.json"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; T0 = time.time(); WIN = 1800


def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", flush=True)


RATE = {SOLQ: 1.0}   # (lamports per raw unit of each quote token, from the last sss's prices, as units.py)
try:
    pr = json.load(open(PJ)); su = (pr.get(WSOL) or {}).get("usdPrice")
    for q, v in pr.items():
        if su and v and v.get("usdPrice") and v.get("decimals") is not None: RATE[q] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
except Exception as ex: prog(f"no prices ({ex!r}): SOL coins only")
CMD = {}
try:
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../deploy/bin/rugsnipe-pnl")).read()
    for x in t.split('UNITS="', 1)[1].split('"', 1)[0].split():
        c, cmd, _ = x.split(":"); CMD[c] = cmd
except Exception: pass

U = {}   # wallet -> dict(name, min_sol, sol, tok, live n, live SOL)
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    n = os.path.basename(f)[:-5]
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    w = cf.get("copy_wallet")
    if not w: continue
    ln, ls = 0, 0.0
    try:
        for l in open(os.path.join(cf.get("state_dir") or f"/var/lib/rugsnipe-{n}", "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            if p.get("paper") or p.get("leg") == "dip" or not p.get("closed_ms"): continue
            ln += 1; ls += p["net_lamports"] / 1e9
    except OSError: pass
    if w in U: U[w]["n"] += ln; U[w]["sol_live"] += ls; continue
    U[w] = dict(name=n, cmd=CMD.get(n, ""), min_sol=float(cf.get("min_sol", 0.5)), sol=bool(cf.get("copy_sol_coins", False)),
                tok=bool(cf.get("copy_token_coins", True)), n=ln, sol_live=ls)
prog(f"{len(U)} copied wallets (running and stopped units)")


def rows():
    for f in sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f)):
        if not os.path.exists(f): continue
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt") as fh:
                for l in fh:
                    try: r = json.loads(l)
                    except Exception: continue
                    if 1.7e9 < (r.get("ts") or 0) < 1.9e9: yield r
        except EOFError: pass


BORN = {}; NB = collections.Counter(); SEEN = set(); B = {}; LIVE = collections.defaultdict(list); n = 0; t_first = None
for r in rows():
    n += 1; m = r.get("mint"); t = r["ts"]; t_first = t_first or t
    if r.get("k") == "c":
        BORN[m] = (t, r.get("creator") or r.get("user")); continue
    if r.get("k") != "t" or not r.get("vtok"): continue
    rate = RATE.get(r.get("quote_mint")); u = r.get("user"); px = (r.get("vquote") or 0) / r["vtok"] * 1e6 * (rate or 0)   # (market cap, SOL)
    for rec in LIVE.get(m, ()):   # (the 30 min after each tracked buy: the highest market cap)
        if t - rec["t0"] <= WIN and px > rec["peak"]: rec["peak"] = px
    if u in U and rate:
        q = (r.get("quote_amount") or 0) * rate / 1e9; k = (u, m)
        if k in B:   # (its own later trades on the coin)
            x = B[k]
            if r["is_buy"]: x["spent"] += q; x["tok"] += r.get("tok") or 0; x["tb"] += r.get("tok") or 0
            else:
                x["back"] += q; x["tok"] -= r.get("tok") or 0
                if x["sold_at"] is None: x["sold_at"] = t
        elif r["is_buy"] and k not in SEEN:
            SEEN.add(k); cfg = U[u]; sc = r.get("quote_mint") == SOLQ
            if q >= cfg["min_sol"] - 1e-9 and (cfg["sol"] if sc else cfg["tok"]):
                bt = BORN.get(m)
                B[k] = dict(t0=t, age=(t - bt[0]) if bt else None, self=bool(bt) and bt[1] == u, mcap=px, size=q, before=NB[m], sc=sc,
                            peak=px, spent=q, back=0.0, tok=r.get("tok") or 0, tb=r.get("tok") or 0, sold_at=None)
                LIVE[m].append(B[k])
    if r["is_buy"]: NB[m] += 1
    if n % 5_000_000 == 0:
        prog(f"{n:,} rows read, {len(B):,} buys tracked")
        cut = t - WIN   # (drop the 30 min windows that are over)
        for mm in [mm for mm, L in LIVE.items() if all(x["t0"] < cut for x in L)]: del LIVE[mm]
prog(f"done reading: {n:,} rows, {len(B):,} first buys of {len(U)} wallets in their units' slices")

med = lambda v: stt.median(v) if v else float("nan")
share = lambda v, f: sum(1 for x in v if f(x)) / len(v) if v else float("nan")
S = collections.defaultdict(list)
for (w, m), x in B.items(): S[w].append(x)
order = sorted(U, key=lambda w: (w != W4, -U[w]["sol_live"]))


def stats(L):
    ag = [x["age"] for x in L if x["age"] is not None]
    done = [x for x in L if x["back"] > 0 and x["tok"] <= 0.01 * x["tb"]]   # (sold out of it on the curve: 99%+ of its tokens)
    own = [(x["back"] - x["spent"]) / x["spent"] * 100 for x in done if x["spent"] > 0]
    pk = [x["peak"] / x["mcap"] for x in L if x["mcap"] > 0]
    hold = [x["sold_at"] - x["t0"] for x in L if x["sold_at"] is not None]
    return dict(n=len(L), aged=len(ag), age=med(ag), a10=share(ag, lambda a: a <= 10), a60=share(ag, lambda a: a <= 60),
                a600=share(ag, lambda a: a <= 600), a3600=share(ag, lambda a: a > 3600), mc=med([x["mcap"] for x in L]),
                mc25=(sorted(x["mcap"] for x in L)[len(L) // 4] if L else float("nan")),
                mc75=(sorted(x["mcap"] for x in L)[3 * len(L) // 4] if L else float("nan")),
                size=med([x["size"] for x in L]), before=med([x["before"] for x in L]), self=share(L, lambda x: x["self"]),
                sc=share(L, lambda x: x["sc"]), pk=med(pk), pk2=share(pk, lambda p: p >= 2), pk3=share(pk, lambda p: p >= 3),
                own=med(own), ownmean=(sum(own) / len(own) if own else float("nan")), ownsol=sum(x["back"] - x["spent"] for x in done),
                nown=len(own), s10=share(hold, lambda h: h <= 10), hold=med(hold))


def lab(w): return (f"{U[w]['cmd']} {U[w]['name']}" if w != W4 else "qqq long (wallet 4)")[:20]


print(f"\nWHAT EACH COPIED WALLET BUYS (its first buy of each coin in its unit's slice, on the tape, {len(U)} wallets, the tape from "
      f"{time.strftime('%b %d', time.gmtime(t_first))}); live = our unit's real closed trades, SOL")
print(f"   {'unit':20s} {'live':>12s} | {'coins':>5s} {'age at its buy (s)':>18s} {'<=10s':>6s} {'<=60s':>6s} {'<=10m':>6s} {'>1h':>5s} | "
      f"{'mcap after its buy (SOL)':>24s} | {'its buy':>7s} {'buys before':>11s} {'own coin':>8s} {'SOL coins':>9s}")
ST = {w: stats(S[w]) for w in order}
for w in order:
    s = ST[w]; u = U[w]
    if not s["n"]: continue
    print(f"   {lab(w):20s} {u['n']:4d} {u['sol_live']:+7.2f} | {s['n']:5d} {s['age']:18.0f} {s['a10']:6.0%} {s['a60']:6.0%} {s['a600']:6.0%} "
          f"{s['a3600']:5.0%} | {s['mc']:8.0f} ({s['mc25']:5.0f}-{s['mc75']:6.0f}) | {s['size']:7.2f} {s['before']:11.0f} {s['self']:8.0%} {s['sc']:9.0%}")
print(f"\nWHAT FOLLOWED ITS BUY: the coin's highest market cap in the 30 min after it, over the market cap its buy left; the wallet's own "
      f"result on the coins it sold out of on the curve; how fast it first sold")
print(f"   {'unit':20s} {'live':>12s} | {'peak 30m':>8s} {'2x+':>5s} {'3x+':>5s} | {'its own: coins':>14s} {'median %':>9s} {'mean %':>8s} "
      f"{'SOL':>9s} | {'sold <=10s':>10s} {'hold median s':>13s}")
for w in order:
    s = ST[w]; u = U[w]
    if not s["n"]: continue
    print(f"   {lab(w):20s} {u['n']:4d} {u['sol_live']:+7.2f} | {s['pk']:7.2f}x {s['pk2']:5.0%} {s['pk3']:5.0%} | {s['nown']:14d} "
          f"{s['own']:+8.1f}% {s['ownmean']:+7.1f}% {s['ownsol']:+9.2f} | {s['s10']:10.0%} {s['hold']:13.0f}")
G = {"qqq (wallet 4)": [x for x in S[W4]],
     "units up live (not qqq)": [x for w in order if w != W4 and U[w]["sol_live"] > 0 for x in S[w]],
     "units down live": [x for w in order if w != W4 and U[w]["sol_live"] < 0 for x in S[w]],
     "units with no live trade": [x for w in order if w != W4 and U[w]["n"] == 0 for x in S[w]]}
print(f"\nTHE GROUPS (every buy of their wallets pooled)")
for g, L in G.items():
    s = stats(L)
    if not s["n"]: continue
    print(f"   {g:26s} coins {s['n']:6d} | age median {s['age']:7.0f} s, <=60 s {s['a60']:4.0%}, >1 h {s['a3600']:4.0%} | mcap median "
          f"{s['mc']:6.0f} SOL ({s['mc25']:.0f}-{s['mc75']:.0f}) | its buy {s['size']:5.2f} | peak 30m {s['pk']:.2f}x, 2x+ {s['pk2']:.0%} | "
          f"own median {s['own']:+.1f}%, mean {s['ownmean']:+.1f}% | sold <=10 s {s['s10']:.0%}")
