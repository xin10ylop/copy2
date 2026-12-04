#!/usr/bin/env python3
# rich.py (`sss rich`): the wallets that make the most money THEMSELVES on the tape (Dec 2; the owner: "the important is that the
# wallet by itself makes a lot of money, this is how we found qqq: we spotted its wallet making a lot, then started to refine").
# Every wallet on the pump-curve tape, ranked by its own realized SOL: each sale against the average cost of the tokens it held
# (curve trades only: a coin it sold after it left the curve counts as still held), token-priced coins valued at the last sss's
# prices. Two passes: the wallets big enough to matter (MIN_COINS+ coins, MIN_SOL+ SOL bought), then their positions. For each
# of the top N: its result a day and without its best coin, days up, coins, median buy, how long it holds, its create-slot buys
# (a launch sniper: not copyable), its token coins and how many of those are priced in a token our routes reach, and, when the
# wide screen has run, how OUR copies of it did on the tape (the picked exit; its token coins we can buy). Then refine the ones
# worth it.
#   sudo /opt/rugsnipe/rvenv/bin/python -I rich.py OUT_DIR [TAPE] [ETC] [WIDE_DIR]      (`sss rich` runs it in the background)
import collections, datetime as dt, glob, gzip, json, os, pickle, sys, time, tomllib
import numpy as np

OUT = sys.argv[1]; TAPE = sys.argv[2] if len(sys.argv) > 2 else "/var/lib/rugsnipe-tape"
ETC = sys.argv[3] if len(sys.argv) > 3 else "/etc/rugsnipe"; WIDE = sys.argv[4] if len(sys.argv) > 4 else ""   # (Dec 3: the wide screen used the model; no copies column unless given)
E_ = os.environ.get; MIN_COINS, MIN_SOL, TOPN = int(E_("MIN_COINS", 20)), float(E_("MIN_SOL", 20)), int(E_("TOPN", 50))
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
T0 = time.time(); RES = os.path.join(OUT, "rich.txt"); os.makedirs(OUT, exist_ok=True); out = open(RES + ".part", "w")


def say(s=""): print(s, flush=True); out.write(s + "\n"); out.flush()


def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min, memory 0 GB: {s}", flush=True)


pr = {}
for f in (os.path.join(OUT, "prices.json"), "/var/lib/rugsnipe-screen/sss/prices.json"):
    try: pr = json.load(open(f)); break
    except Exception: pass
su = (pr.get(WSOL) or {}).get("usdPrice"); RATE = {SOLQ: 1.0}
for q, v in pr.items():
    if su and v and v.get("usdPrice") and v.get("decimals") is not None: RATE[q] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
REACHED = {SOLQ, WSOL}; UNITS = {}
for f in glob.glob(os.path.join(ETC, "long*.toml")):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    REACHED |= set(cf.get("floats", []))
    if cf.get("copy_wallet"): UNITS.setdefault(cf["copy_wallet"], os.path.basename(f)[:-5])
    try:
        for l in open(os.path.join(cf.get("state_dir") or "", "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            if not p.get("paper") and p.get("quote_mint"): REACHED.add(p["quote_mint"])
    except OSError: pass
FILES = sorted(glob.glob(os.path.join(TAPE, "tape_*.jsonl*")))


def rows():
    for f in FILES:
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt") as fh:
                for l in fh:
                    try: r = json.loads(l)
                    except Exception: continue
                    if r.get("k") == "t": yield r
        except (EOFError, OSError): pass


# pass A: every wallet's coins and SOL bought, every coin's first slot
coins = collections.Counter(); bought = collections.defaultdict(float); slot0 = {}; seen = set(); n = 0; t_first = t_last = None
for r in rows():
    n += 1; m, u = r["mint"], r["user"]
    if m not in slot0: slot0[m] = r["slot"]
    t = r["ts"]; t_first = t if t_first is None else t_first; t_last = t
    if r["is_buy"]:
        rt = RATE.get(r.get("quote_mint"))
        if rt: bought[u] += (r.get("quote_amount") or 0) * rt / 1e9
        if (u, m) not in seen: seen.add((u, m)); coins[u] += 1
    if n % 5_000_000 == 0: prog(f"pass 1 (every wallet's size): {n:,} trades, {len(coins):,} wallets")
del seen
BIGW = {u for u, k in coins.items() if k >= MIN_COINS and bought[u] >= MIN_SOL}
prog(f"pass 1 done: {len(coins):,} wallets bought, {len(BIGW):,} with {MIN_COINS}+ coins and {MIN_SOL}+ SOL bought")
del bought
# pass B: their positions, realized by day; their buys (size, token coin, reached, create slot) and holds
pos = {}; real = collections.defaultdict(lambda: collections.defaultdict(float)); bycoin = collections.defaultdict(float)
info = collections.defaultdict(lambda: dict(buys=[], tok=0, tokr=0, cs=0, n=0, holds=[], last=0, h=[0, 0]))
MID = (t_first + t_last) / 2   # (Dec 4: the halves sss find judges on, by time)
first_buy = {}; n = 0
for r in rows():
    n += 1; u = r["user"]
    if u not in BIGW: continue
    m = r["mint"]; rt = RATE.get(r.get("quote_mint")); v = (r.get("quote_amount") or 0) * rt / 1e9 if rt else None; tk = float(r.get("tok") or 0)
    w = info[u]; key = (u, m)
    if r["is_buy"]:
        w["last"] = max(w["last"], r["ts"])
        if key not in first_buy:
            first_buy[key] = r["ts"]; w["n"] += 1; w["cs"] += r["slot"] == slot0.get(m)
            if r.get("quote_mint") != SOLQ: w["tok"] += 1; w["tokr"] += r.get("quote_mint") in REACHED
            if v is not None and len(w["buys"]) < 500: w["buys"].append(v)
            # (Dec 4: the copies sss find can test: first buys of 0.5+ SOL in a coin our routes buy, by half)
            if v is not None and v >= 0.5 and (r.get("quote_mint") in (SOLQ, WSOL) or r.get("quote_mint") in REACHED): w["h"][r["ts"] >= MID] += 1
        if v is not None: p = pos.setdefault(key, [0.0, 0.0]); p[0] += v; p[1] += tk
    elif v is not None:
        p = pos.get(key)
        if p and p[1] > 0 and tk > 0:
            sold = min(tk, p[1]); cost = p[0] * sold / p[1]; pnl = v * sold / tk - cost
            real[u][int(r["ts"] // 86400)] += pnl; bycoin[key] += pnl; p[0] -= cost; p[1] -= sold
            if key in first_buy and len(w["holds"]) < 500 and p[1] <= 1e-9 * max(1.0, tk): w["holds"].append(r["ts"] - first_buy[key])
    if n % 5_000_000 == 0: prog(f"pass 2 (their own results): {n:,} trades")
best = collections.defaultdict(float)
for (u, m), x in bycoin.items(): best[u] = max(best[u], x)
# our copies of them on the tape (the wide screen's joined copies, when it ran): % a copy with the picked exit
CP = collections.defaultdict(lambda: [[], []])
try:
    with open(os.path.join(WIDE, "copies.pkl"), "rb") as fh: S = pickle.load(fh)
    for c, ob in zip(S["copies"], S["O_best"]):
        if c["refused"]: continue
        CP[c["wallet"]][0].append(ob)
        if c.get("solcoin") is False: CP[c["wallet"]][1].append(ob)
    cpnote = f"our copies on the tape: the wide screen's ({WIDE})"
except Exception:
    cpnote = "our copies: not judged here (the fixed setup tests them on their raw data, step 2)"
days = max(1e-9, (t_last - t_first) / 86400)
R = sorted(((sum(real[u].values()), u) for u in BIGW if u in real), reverse=True)
say(f"THE RICH LIST of {dt.datetime.now(dt.timezone.utc):%b %d %H:%M} UTC: every wallet's OWN realized SOL on the tape "
    f"{dt.datetime.fromtimestamp(t_first, dt.timezone.utc):%b %d %H:%M} to {dt.datetime.fromtimestamp(t_last, dt.timezone.utc):%b %d %H:%M} UTC "
    f"({days:.1f} days, pump curve trades); {len(BIGW):,} wallets with {MIN_COINS}+ coins and {MIN_SOL:g}+ SOL bought; the top {TOPN} that a copy can follow:")
say(f"   own SOL = realized on its sales; w/o best = without its best coin; up = days it gained; hold = median s from its buy to its last "
    f"sale; snipe = its buys in the coin's first slot; fast = its coins sold out within 10 s of its buy (not copyable: iii's wallet); token = token-priced coins, reach = of those, priced in a token our routes "
    f"reach; {cpnote}, % a copy, all / its token coins")
say(f"   {'#':>3s} {'wallet':44s} {'own SOL':>8s} {'a day':>7s} {'w/o best':>8s} {'up':>5s} {'coins':>5s} {'med buy':>7s} {'hold s':>6s} "
    f"{'snipe':>5s} {'fast':>5s} {'token':>5s} {'reach':>5s} | {'copies':>6s} {'all':>6s} {'token':>6s} | last buy (UTC)")
def row(k, tot, u):
    w = info[u]; dd = real[u]; b = sorted(w["buys"]); h = sorted(w["holds"]); cp = CP.get(u, [[], []])
    say(f"   {k:3d} {u:44s} {tot:+8.1f} {tot / days:+7.1f} {tot - best[u]:+8.1f} {sum(1 for x in dd.values() if x > 0):2d}/{len(dd):<2d} "
        f"{w['n']:5d} {b[len(b) // 2] if b else 0:7.2f} {h[len(h) // 2] if h else -1:6.0f} {w['cs'] / max(1, w['n']):5.0%} "
        f"{sum(1 for x in h if x <= 10) / max(1, len(h)):5.0%} "
        f"{w['tok'] / max(1, w['n']):5.0%} {w['tokr'] / max(1, w['tok']) if w['tok'] else 0:5.0%} | {len(cp[0]):6d} "
        f"{np.mean(cp[0]) if cp[0] else float('nan'):+6.1f} {np.mean(cp[1]) if cp[1] else float('nan'):+6.1f} | "
        f"{dt.datetime.fromtimestamp(w['last'], dt.timezone.utc):%m-%d %H:%M}" + (f"  OURS {UNITS[u]}" if u in UNITS else ""))


# (Dec 2, the first box run: the raw top 50 were launchers buying in a coin's first slot, sellers within seconds, launch groups and
# high-speed bots, none copyable. The list now ranks only wallets a copy can follow; the rule, fixed here: under 30% of its buys in
# a coin's first slot, under 30% of its coins sold out within 10 s, a median hold of 20+ s, a median buy of 0.3+ SOL (our copies
# take 0.5+), a buy in the last 48 h of the tape)
def why_not(u):
    w = info[u]; b = sorted(w["buys"]); h = sorted(w["holds"])
    # (no first-slot rule: wallet 4 itself buys 59% of its coins in the coin's first slot, 3XeFcZKS 32%, and both are copied at
    # a profit; a launcher that also flips is caught by the fast rule)
    if h and sum(1 for x in h if x <= 10) >= 0.3 * len(h): return "fast seller (30%+ sold within 10 s)"
    if h and h[len(h) // 2] < 20: return "median hold under 20 s"
    if not b or b[len(b) // 2] < 0.3: return "small buyer (median buy under 0.3 SOL)"
    if w["last"] < t_last - 48 * 3600: return "quiet 48+ h"
    return None


why = collections.Counter(); OK = []
for tot, u in R:
    r_ = why_not(u)
    if r_: why[r_] += 1
    else: OK.append((tot, u))
say(f"   COPYABLE wallets only ({len(OK):,} of {len(R):,}; left out: " + ", ".join(f"{k} {v:,}" for k, v in why.most_common()) + "), by own SOL:")
for k, (tot, u) in enumerate(OK[:TOPN]): row(k + 1, tot, u)
# (Dec 3: the copyable list, best first, for `sss find`, step 2 of the fixed setup)
# (Dec 3, the owner: "what is the most logical?": every copyable wallet that can pass, no cut by rank: made money itself, and 40+ coins
# bought on the tape, enough for 20+ copies in each half)
# (Dec 4: 40+ coins let through 2,575 wallets, 103 parts, more than a day; most could never pass: the pass needs 20+ copies in EACH
# half, and those are buys of 0.5+ SOL in coins our routes buy. Now exactly that, counted here; whoever cannot reach it is not tested)
# (Dec 5, the owner: "you sure you are searching correctly?": no. "Made money itself" is its own SOL over the WHOLE tape, the 9 test
# days of `sss find rolling` included: the list it ranks from had already kept the wallets that did well on those days, a look at the
# answer. CLEAN=1 (`sss find clean`) drops it: every copyable wallet with the buys, whatever it made; scale.py's OWNPOS=1 asks "made
# money itself" on the days before each test day only)
CLEAN = E_("CLEAN") == "1"
FL = [(tot, u) for tot, u in OK if (CLEAN or tot > 0) and min(info[u]["h"]) >= 20]
say(f"   FOR SSS FIND: {len(FL):,} of the {len(OK):,} copyable wallets " + ("" if CLEAN else "made money themselves and ") +
    f"have 20+ buys of 0.5+ SOL in coins our routes buy in each half of the tape (rich_top.json)" +
    (f"; {sum(1 for tot, _ in FL if tot <= 0):,} of them lost money themselves over the tape (CLEAN: kept)" if CLEAN else ""))
try: json.dump([dict(wallet=u, own=round(tot, 2), ours=UNITS.get(u), coins=info[u]["n"], h=info[u]["h"]) for tot, u in FL], open(os.path.join(OUT, "rich_top.json"), "w"))
except OSError: pass
rank = {u: k + 1 for k, (_, u) in enumerate(OK)}
say("   our running units' wallets in that ranking:")
for u, n in sorted(UNITS.items(), key=lambda x: rank.get(x[0], 10 ** 9)):
    if u in info and u in real: row(rank.get(u, 0), sum(real[u].values()), u)
say(f"   (the raw top 10, every wallet: " + ", ".join(f"{u[:8]} {tot:+.0f}" for tot, u in R[:10]) + ")")
say(f"   Done in {(time.time() - T0) / 60:.0f} min. Next: the ones worth it refined (their coins we can buy, our exit, the checklist).")
out.close(); os.replace(RES + ".part", RES)
