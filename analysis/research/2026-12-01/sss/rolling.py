#!/usr/bin/env python3
# rolling.py (Dec 4; the owner: "maybe our search is wrong, the way we are filtering and searching ... build it"): the search without
# a setup fitted to each wallet. Every wallet in a part of sss find's saved raw coins, on a few FIXED exits only (the same for all),
# its buys of 0.5+ SOL in coins our routes buy (our price at most 1.5x its), ONE copy at a time at 0.25 SOL as a bot would; kept by
# day: each bought copy's SOL under each exit, and the wallet itself (its own SOL on its coins within the copy's 30 min, its sales
# within 10 s, its coins). rollrank.py then picks wallets each day on the days BEFORE it only, and scores them on that day.
#   sudo /opt/rugsnipe/rvenv/bin/python -I rolling.py PART_DIR [/etc/rugsnipe]
import collections, glob, json, os, pickle, sys, time, tomllib
import numpy as np

OUT = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"
T0 = time.time(); BIG = 10 ** 9; SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
STAKE_C = 0.25; COST = 0.0064; W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
C = S["copies"]; STAKE = S["stake"]
if not any("od" in c for c in C[:5000] if "pr" in c): sys.exit("copies without each trade's side: sell pressure would never fire")

# the fixed exits (tp, trail [arm, drop], timer s, stall s, sell pressure [n, w, from], its sale followed, stop): no search
EXITS = {
    "qqq": (4.0, (1.5, 0.4), 600, 180, (5, 60, 30), "early", None),   # wallet 4's live exit
    "std": (3.0, None, 420, 240, None, "never", None),                 # the old standard: tp 3x, 420 s, stall 240
    "run": (None, (2.0, 0.4), None, None, None, "never", None),         # let it run: trail from 2x at 40%, 30 min
    "quick": (1.5, None, 120, None, None, "never", None),               # take 1.5x fast: 120 s
}
# (Dec 4, the owner: "has it tried 2x for example or it found that 1.5 is the best?": the quick exit's neighbours, take profit x timer,
# nothing else; "t1.5/120" is "quick" again)
# (Dec 3, the owner: "have we tested 1.3 and 1.4x?": no, 1.5x was the lowest; 1.2 / 1.3 / 1.4x added on the same grid)
# (and "1.3 ? 1.25?": 1.1, 1.15, 1.25 too, to see where the lower take profit stops paying)
for tp_ in (1.1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.5, 2.0, 2.5, 3.0):
    for tm_ in (60, 120, 300, None):
        # (and the owner: "maybe 1 fixed sell pressure should be applied, and try with and without timer": wallet 4's sell pressure,
        # 5 more sales than buys in 60 s from 30 s, on each; "none" = no timer, the copy held to its take profit or the 30 min end)
        for ps_ in (None, (5, 60, 30)):
            EXITS[f"t{tp_:g}/{tm_ or 'none'}" + ("+p" if ps_ else "")] = (tp_, None, tm_, None, ps_, "never", None)


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def sale(c, x, why=False):
    """the index of the trade our sale fills on, under exit x (as slices.py's live exit: the first trade a slot after the decision)"""
    tp, tr, tm, st, ps, fo, sl = x
    pr, ar, slr, nr, d_ = c["pr"], c["ar"], c["slr"], c["nr"], c.get("dec") or {}; end = nr - 1; prem = float(c.get("prem") or 1.0)

    def ex(i):
        return BIG if i is None else min(int(np.searchsorted(slr, slr[i] + 1, "left")), end)
    pk = np.maximum.accumulate(pr); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    od = c.get("od"); fx = BIG; pc = BIG
    if ps is not None and od is not None and len(od) == nr:
        net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)]); lo = np.searchsorted(ar, ar - ps[1], side="left")
        pc = ex(first((net[1:] - net[lo] >= ps[0]) & (ar >= ps[2])))
    fi = d_.get("its")
    if fi is not None and (fo == "always" or (fo == "early" and 30 <= ar[fi] < 290 and pr[fi] < 1.5)): fx = ex(fi)
    R = (("take profit", BIG if tp is None else ex(first(pr >= tp))), ("trail", BIG if tr is None else ex(first((pk >= tr[0]) & (pr <= (1 - tr[1]) * pk)))),
         ("stop", BIG if sl is None else ex(first(pr <= sl))), ("timer", BIG if tm is None else ex(first(ar >= tm))),
         ("stall", BIG if st is None else ex(first((pk >= prem) & (ar - lasthi >= st)))), ("sell pressure", pc), ("its sale", fx), ("end", end))
    i = min(v for _, v in R)
    # (Dec 4, the owner: "what percentage of their copies for each bot hit tp": which rule sold it; on a tie the first named; "end" = the
    # coin's last trade on the curve before 30 min (it graduated or died))
    return (i, next(k for k, v in R if v == i)) if why else i


# (Dec 5: live, 15 of the 10 slots' 17 buys in 3 hours were refused by the 1.15x cap, while the test, entering at the END of its slot,
# had counted these wallets' copies as bought: the snipers come one slot later, where our buy lands (sss exec: in its slot 3, one later
# 6). THE LANDING: our buy priced where it lands. "land1": after the first trade of the next slot that trades (we are the second in
# it); "landslot": after the last trade of that slot (we are its last). Refused over the cap there; our tokens are fewer by the price
# we pay over the end of its slot (the sale's SOL scaled by prem / entry, a small stake's approximation); the exit starts after it.)
def landed(c, mode):
    pr, slr = c["pr"], c["slr"]
    if c["nr"] < 2: return None
    k = 0 if mode == "land1" else int(np.searchsorted(slr, slr[0], "right")) - 1
    if k + 1 >= c["nr"]: return None
    ent = float(pr[k]); pm = float(c.get("prem") or 1.0)
    if not ent == ent or ent <= 0: return None
    f = pm / ent; sl_ = slice(k + 1, None); nc = dict(c)
    vr = np.asarray(c["vr"], float); vr = (vr + STAKE + 0.0064) * f - STAKE - 0.0064
    nc.update(prem=ent, pr=pr[sl_], ar=c["ar"][sl_], slr=c["slr"][sl_], nr=c["nr"] - k - 1, vr=vr[sl_].astype(np.float32),
              od=(c["od"][sl_] if c.get("od") is not None and len(c["od"]) == c["nr"] else c.get("od")))
    fi = (c.get("dec") or {}).get("its"); nc["dec"] = dict(its=(fi - k - 1) if fi is not None and fi > k else None)
    return nc


# (and ONLY_EXITS=key,key: only those exits computed, merged into the rolling.json already there, the others kept: a new variant on
# 128 parts in minutes instead of hours)
ONLY_EXITS = [x for x in os.environ.get("ONLY_EXITS", "").split(",") if x]
LANDALL = os.environ.get("LANDALL") == "1"
# (Dec 5, the owner: "have you tried to raise the cap ... 1.25 and raise from 1.15?": LANDCAPS / LANDKINDS / LANDEXITS narrow or
# widen the LANDALL grid, LANDOUT names its file, so a cap run does not overwrite the exit run)
LANDCAPS = [float(x) for x in os.environ.get("LANDCAPS", "1.15,1.5").split(",") if x]
LANDKINDS = [x for x in os.environ.get("LANDKINDS", "all,tok,sol").split(",") if x]
LANDEXITS = [x for x in os.environ.get("LANDEXITS", "").split(",") if x]
LANDOUT = os.environ.get("LANDOUT", "rolling_land.json")
REACHED = {SOLQ, WSOL}
try: ANCHORS = {WSOL, *(tomllib.load(open(os.path.join(ETC, "long.toml"), "rb")).get("floats") or [])}   # (the floats the bots hold now)
except Exception: ANCHORS = None
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]; REACHED.update(f_ for f_ in (cf.get("floats") or []) if ANCHORS is None or f_ in ANCHORS)
    try:
        for l in open(os.path.join(cf.get("state_dir") or f"/var/lib/rugsnipe-{n}", "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            # (Dec 3: only through an anchor the bot still holds; a coin once reached through a float since sold (USDC, NVDAx) is
            # skipped live, "route: no anchor reaches ...", and was counted here)
            if not p.get("paper") and p.get("quote_mint") and (ANCHORS is None or p.get("anchor") in ANCHORS): REACHED.add(p["quote_mint"])
    except OSError: pass
try: QUOTE = json.load(open(os.path.join(OUT, "quotes.json")))
except Exception: QUOTE = {}
BY = collections.defaultdict(list)
for c in C:
    if "pr" in c and not c.get("refused") and c.get("solcoin") is not None and c["sol"] >= 0.5 - 1e-9 \
            and (c.get("solcoin") or QUOTE.get(c["mint"]) in REACHED):
        BY[c["wallet"]].append(c)

R = {}
for w, rows in BY.items():
    rows.sort(key=lambda c: c["t"]); r = dict(ex={}, own={}, fast={}, coins={})
    sets = [(k, x, rows) for k, x in EXITS.items()]
    # (Dec 4, the owner on the chosen exit: "these are token buys? ... yes check": the same exit on its SOL coins only and on its token
    # coins only, each as if a bot copied only that kind)
    for kd in ("sol", "tok"):
        sets.append((f"t1.5/120+p|{kd}", EXITS["t1.5/120+p"], [c for c in rows if bool(c["solcoin"]) == (kd == "sol")]))
    # (Dec 3 night, the owner on p02: "something is wrong check": the take profit is measured from ITS price, and our price may be up to
    # 1.5x its; a copy bought at 1.3x+ its price sells at once at a loss of the round trip. The slots' exit with our price capped
    # lower (a copy over the cap is not bought), and with the take profit measured from our own price instead)
    for cap in (1.1, 1.2, 1.25):
        sets.append((f"t1.3/120+p|cap{cap:g}", EXITS["t1.3/120+p"], [c for c in rows if float(c.get("prem") or 1.0) <= cap + 1e-9]))
    sets.append(("t1.3/120+p|fill", "fill", rows))
    # (Dec 4, the owner: "why does it simply not count 20% after we buy ... just fix it": the slots as they run now, our price capped at
    # 1.15x its, the take profit 1.2x its price or 1.2x OUR fill; with the cap no copy is bought over its target, so the instant sale a
    # slot later, which the tests valued too kindly, is out of both)
    cap_ = [c for c in rows if float(c.get("prem") or 1.0) <= 1.15 + 1e-9]
    sets.append(("t1.2/120+p|cap1.15", EXITS["t1.2/120+p"], cap_))
    sets.append(("t1.2/120+p|cap1.15fill", "fill1.2", cap_))
    for md in ("land1", "landslot"):
        L_ = [x for x in (landed(c, md) for c in rows) if x is not None and float(x["prem"]) <= 1.15 + 1e-9]
        sets.append((f"t1.2/120+p|cap1.15fill|{md}", "fill1.2", L_))
    if ONLY_EXITS: sets = [x for x in sets if x[0] in ONLY_EXITS]
    # (Dec 5, `sss find clean landall`: at the landing price the 1.2x / 120 s scalp keeps +0.3 to +12 SOL of its +13 to +30 (top 10
    # traders, 10 days): that exit was chosen for an entry we do not get. LANDALL=1: the exit FAMILIES at the landing price, nothing
    # else computed, written to rolling_land.json: wallet 4's live exit, the old standard, the 2x / 40% trail (take profit over ITS
    # price, as qqq runs), and the quick take profits 1.2x / 120 s, 1.5x / 120 s, 2x / 300 s over OUR fill (as the slots run), each
    # with our price capped at 1.15x or 1.5x its, on all coins, token coins only, SOL coins only; landed first or last in the slot.)
    if LANDALL:
        sets = []
        for md in ("land1", "landslot"):
            Lm = [x for x in (landed(c, md) for c in rows) if x is not None]
            for cap in LANDCAPS:
                Lc = [x for x in Lm if float(x["prem"]) <= cap + 1e-9]
                for kd in LANDKINDS:
                    Lk = Lc if kd == "all" else [x for x in Lc if bool(x["solcoin"]) == (kd == "sol")]
                    for nm, x in (("qqq", EXITS["qqq"]), ("std", EXITS["std"]), ("run", EXITS["run"]),
                                  ("t1.2/120+p", ("fillx", 1.2, EXITS["t1.2/120+p"])), ("t1.25/120+p", ("fillx", 1.25, EXITS["t1.25/120+p"])),
                                  ("t1.3/120+p", ("fillx", 1.3, EXITS["t1.3/120+p"])), ("t1.5/120+p", ("fillx", 1.5, EXITS["t1.5/120+p"])),
                                  ("t2/300+p", ("fillx", 2.0, EXITS["t2/300+p"]))):
                        if LANDEXITS and nm not in LANDEXITS: continue
                        sets.append((f"{nm}|cap{cap:g}|{kd}|{md}", x, Lk))
                    # (Dec 5, the owner: "depending on what we paid above, adjust tp, with a maximum": the target over OUR fill
                    # grows with what we paid over its price: 1.2 + k x (our price / its price - 1), at most M; e.g. k 1, M 1.3:
                    # paid 1.00x -> +20%, 1.05x -> +25%, 1.10x -> +30%)
                    for k_ in (1, 2):
                        for m_ in (1.3, 1.5):
                            nm = f"adj{k_}m{m_:g}"
                            if LANDEXITS and nm not in LANDEXITS: continue
                            sets.append((f"{nm}|cap{cap:g}|{kd}|{md}", ("adj", k_, m_, EXITS["t1.2/120+p"]), Lk))
    if w == W4:   # (wallet 4 as qqq copies it: its token coins of 1.3+ SOL, qqq's exit)
        sets.append(("qqq live", EXITS["qqq"], [c for c in rows if not c["solcoin"] and c["sol"] >= 1.3 - 1e-9]))
    for k, x, rr in sets:
        held = 0.0; D = collections.defaultdict(list)
        WHY = collections.Counter() if k == "t1.5/120+p" else None; WD = {}
        for c in rr:   # (one copy at a time: a buy while our copy is still held is missed)
            if c["t"] < held: continue
            if WHY is not None: i, wy = sale(c, x, True); WHY[wy] += 1; WD.setdefault(str(c["day"]), collections.Counter())[wy] += 1
            elif x == "fill":   # (take profit 1.3x OUR price: its price x the premium we paid)
                t_ = EXITS["t1.3/120+p"]; i = sale(c, (1.3 * float(c.get("prem") or 1.0),) + t_[1:])
            elif isinstance(x, tuple) and x[0] == "adj":   # (take profit over OUR fill, 1.2 + k x what we paid over its price, at most M)
                pm = float(c.get("prem") or 1.0); i = sale(c, (pm * min(x[2], 1.2 + x[1] * max(0.0, pm - 1.0)),) + x[3][1:])
            elif isinstance(x, tuple) and x[0] == "fillx":   # (take profit x[1] over OUR fill)
                i = sale(c, (x[1] * float(c.get("prem") or 1.0),) + x[2][1:])
            elif x == "fill1.2":
                t_ = EXITS["t1.2/120+p"]; i = sale(c, (1.2 * float(c.get("prem") or 1.0),) + t_[1:])
            else: i = sale(c, x)
            held = c["t"] + max(float(c["ar"][i]), 1.0)
            # (Dec 3: the copies were valued at 0.5 SOL with 0.0064 SOL a round trip; scaled to 0.25 that cost halved, but a
            # transaction's fee and tip do not shrink with the stake: the full round trip charged again at 0.25)
            D[str(c["day"])].append(round(float(c["vr"][i]) / STAKE * STAKE_C - COST * (1 - STAKE_C / STAKE), 5))
        r["ex"][k] = D
        if WHY is not None: r["why"] = dict(WHY); r["whyd"] = {d: dict(v) for d, v in WD.items()}
    for c in rows:   # (the wallet itself)
        d = str(c["day"]); r["coins"][d] = r["coins"].get(d, 0) + 1
        fi = (c.get("dec") or {}).get("its"); fz = r["fast"].setdefault(d, [0, 0]); fz[1] += 1
        if fi is not None and c["ar"][fi] <= 10: fz[0] += 1
        rw = c.get("raw")
        if not rw: continue
        m1 = rw["who"] == 1; bb = rw["buy"] == 1
        sp = c["sol"] + float(rw["sol"][m1 & bb].sum()); bk = float(rw["sol"][m1 & ~bb].sum())
        if bk > 0: o = r["own"].setdefault(d, [0.0, 0.0]); o[0] += bk - sp; o[1] += sp
    R[w] = r
if LANDALL:
    json.dump(dict(stake=STAKE_C, wallets={w: dict(ex=r["ex"], coins=r["coins"]) for w, r in R.items()}), open(os.path.join(OUT, LANDOUT), "w"))
elif ONLY_EXITS:   # merge: the chosen exits into the rolling.json already there
    try: old = json.load(open(os.path.join(OUT, "rolling.json")))
    except Exception: old = dict(stake=STAKE_C, exits={}, wallets={})
    for w, r in R.items():
        o = old["wallets"].setdefault(w, r)
        if o is not r:
            for k in ONLY_EXITS:
                if k in r["ex"]: o["ex"][k] = r["ex"][k]
    json.dump(old, open(os.path.join(OUT, "rolling.json"), "w"))
else:
    json.dump(dict(stake=STAKE_C, exits={k: str(v) for k, v in EXITS.items()}, wallets=R), open(os.path.join(OUT, "rolling.json"), "w"))
print(f"done in {(time.time() - T0) / 60:.1f} min: {len(R)} wallets, {sum(len(v) for v in BY.values()):,} buys of 0.5+ SOL", flush=True)
