#!/usr/bin/env python3
# slotpnl.py (`sss find slots`; Dec 3, the owner: "give me the total pnl of the live setting after the 1.3x, at 0.25 sol stakes and 0.5
# and 1 sol over the whole tape"): the pick slots AS THEY RUN, read from their live configs (wallet, buy floor, coin kinds, take profit,
# timer, sell pressure, daily stop), replayed on sss find's saved raw coins over every saved day: one coin at a time per slot, a coin
# another slot holds is skipped (the units skip each other's coins), no new buy once a slot's day (UTC) is down its daily stop (scaled
# with the stake). Each copy's SOL at 0.25 / 0.5 / 1 SOL: the copies are valued at 0.5 SOL on the curve with our buy in it, and scaled;
# the round trip's 0.0064 SOL charged in full at every stake. The same with the old 1.5x take profit beside it.
# NOT a test: the slots were picked on these same days (in-sample). The honest number is sss find rolling's (picked on the days before).
#   sudo /opt/rugsnipe/rvenv/bin/python -I slotpnl.py FIND_DIR [/etc/rugsnipe]
import collections, datetime as dt, glob, json, os, pickle, sys, tomllib
import numpy as np

F = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"
BIG = 10 ** 9; COST = 0.0064; SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
STAKES = (0.25, 0.5, 1.0)

SLOTS = {}; STOPPED = []
# (Dec 3, the owner: "for the sol, review if the floats level is too much and free sol": qqq's buys too, for the floats it pays with)
try: QQ = tomllib.load(open(os.path.join(ETC, "long.toml"), "rb"))
except Exception: QQ = {}
FLOATS = list(QQ.get("floats") or [])
for f in sorted(glob.glob(os.path.join(ETC, "long-p[0-9][0-9].toml"))):
    cf = tomllib.load(open(f, "rb")); n = os.path.basename(f)[5:-5]
    # (a stopped slot keeps its config: skipped by its KILL file, as the unit itself refuses new buys)
    if os.path.exists(os.path.join(cf.get("state_dir") or f"/var/lib/rugsnipe-long-{n}", "KILL")): STOPPED.append(n); continue
    for k in ("trail", "follow_early_s"):
        if cf.get(k): sys.exit(f"{n}: {k} set; this replay knows take profit, timer and sell pressure only")
    if cf.get("stall_s") or cf.get("stop") or cf.get("follow_its_sell"): sys.exit(f"{n}: stall / stop / its sale set; not replayed here")
    SLOTS[cf["copy_wallet"]] = dict(name=n, min_sol=float(cf.get("min_sol", 0.5)), stake=float(cf.get("stake_sol", 0.25)),
                                    tp=float(cf.get("take_profit") or 0) or None, tm=int(cf.get("max_hold_s") or 0) or None,
                                    fill=bool(cf.get("tp_from_fill", False)),
                                    ps=tuple(cf.get("sell_pressure") or ()) or None, cap=1 + float(cf.get("max_premium", 0.5)),
                                    dstop=float(cf.get("daily_stop_sol", 0.5)), sol=cf.get("copy_sol_coins", True),
                                    tok=cf.get("copy_token_coins", True))
if not SLOTS: sys.exit(f"no long-pNN.toml in {ETC}")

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


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def sale(c, tp, tm, ps):
    """the index of the trade our sale fills on (rolling.py's sale, take profit / timer / sell pressure only), and the rule"""
    pr, ar, slr, nr = c["pr"], c["ar"], c["slr"], c["nr"]; end = nr - 1

    def ex(i):
        return BIG if i is None else min(int(np.searchsorted(slr, slr[i] + 1, "left")), end)
    od = c.get("od"); pc = BIG
    if ps is not None and od is not None and len(od) == nr:
        net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)]); lo = np.searchsorted(ar, ar - ps[1], side="left")
        pc = ex(first((net[1:] - net[lo] >= ps[0]) & (ar >= ps[2])))
    R = (("take profit", BIG if tp is None else ex(first(pr >= tp))), ("timer", BIG if tm is None else ex(first(ar >= tm))),
         ("sell pressure", pc), ("end", end))
    i = min(v for _, v in R)
    return i, next(k for k, v in R if v == i)


# every buy of the slots' wallets that a slot would try, with its sale under both take profits (the stake does not change when we sell)
B = []; STK = None; QB = []   # (QB: qqq's buys, the token coins of its floor its config copies, with the token paid in)
for d in sorted(glob.glob(os.path.join(F, "part_*"))):
    p = os.path.join(d, "copies.pkl")
    if not os.path.exists(p): continue
    with open(p, "rb") as fh: S = pickle.load(fh)
    STK = STK or S["stake"]
    try: QUOTE = json.load(open(os.path.join(d, "quotes.json")))
    except Exception: QUOTE = {}
    for c in S["copies"]:
        if QQ and c["wallet"] == QQ.get("copy_wallet") and not c.get("refused") and c.get("solcoin") is False \
                and c["sol"] >= float(QQ.get("min_sol", 1.3)) - 1e-9:
            QB.append(dict(t=float(c["t"]), day=int(c["day"]), q=QUOTE.get(c["mint"])))
        s = SLOTS.get(c["wallet"])
        if s is None or "pr" not in c or c.get("refused") or c.get("solcoin") is None or c["sol"] < s["min_sol"] - 1e-9: continue
        if not (s["sol"] if c["solcoin"] else s["tok"]): continue
        if not (c["solcoin"] or QUOTE.get(c["mint"]) in REACHED): continue
        if float(c.get("prem") or 1.0) > s["cap"] + 1e-9: continue
        row = dict(w=c["wallet"], mint=c["mint"], t=float(c["t"]), day=int(c["day"]), q=SOLQ if c["solcoin"] else QUOTE.get(c["mint"]))
        # (Dec 4: tp_from_fill = the take profit over OUR fill: its price x the premium we paid, as the bot's entry_px)
        tpl = s["tp"] * float(c.get("prem") or 1.0) if (s["fill"] and s["tp"]) else s["tp"]
        for lab, tp in (("live", tpl), ("1.5x", 1.5)):
            i, why = sale(c, tp, s["tm"], s["ps"])
            row[lab] = (float(c["vr"][i]), max(float(c["ar"][i]), 1.0), why)
        B.append(row)
    del S
    print(f"   read {os.path.basename(d)}: {len(B):,} buys so far", file=sys.stderr, flush=True)
B.sort(key=lambda r: r["t"])
if not B: sys.exit("no buy of the slots' wallets in the saved coins")
day = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
days = sorted({r["day"] for r in B})


SD = collections.defaultdict(float)   # (Dec 4: slot x day, the live setting at 0.25, for the halves)
SH = collections.defaultdict(list)    # (Dec 4: each slot's copies at 0.25, (SOL, the rule that sold it), for the shape)


def run(lab, stake):
    """the 20 slots together, as the units trade: SOL by day and by slot, copies, sold by"""
    held = {}; busy = {}; dsum = collections.defaultdict(float); per_day = collections.defaultdict(float)
    per_slot = collections.defaultdict(lambda: [0.0, 0]); why = collections.Counter(); n = 0; taken = []
    global SD; SD = collections.defaultdict(float) if (lab, stake) == ("live", 0.25) else SD
    for r in B:
        w = r["w"]; s = SLOTS[w]
        if busy.get(w, 0) > r["t"]: continue                                   # (one coin at a time)
        if held.get(r["mint"], 0) > r["t"]: continue                            # (another slot holds this coin)
        if dsum[(w, r["day"])] <= -s["dstop"] / s["stake"] * stake + 1e-12: continue   # (its daily stop, scaled with the stake)
        vr, hold, wy = r[lab]
        v = (vr + COST) / STK * stake - COST                                    # (valued at STK with the round trip in it)
        busy[w] = held[r["mint"]] = r["t"] + hold
        dsum[(w, r["day"])] += v; per_day[r["day"]] += v
        if (lab, stake) == ("live", 0.25): SD[(w, r["day"])] += v
        per_slot[w][0] += v; per_slot[w][1] += 1; why[wy] += 1; n += 1
        taken.append((r["q"], r["t"], r["t"] + hold, v))
        if (lab, stake) == ("live", 0.25): SH[w].append((v, wy))
    return per_day, per_slot, why, n, taken


print(f"SSS FIND SLOTS: the {len(SLOTS)} pick slots as they run now (their configs in {ETC}; stopped, left out: "
      f"{', '.join(STOPPED) or 'none'}), replayed on sss find's saved coins, "
      f"{day(days[0])} to {day(days[-1])} ({len(days)} days); one coin at a time per slot, the slots skip each other's coins, each slot's "
      f"daily stop scaled with the stake; the round trip {COST} SOL at every stake. NOT a test: the slots were picked on these days.")
L = {(lab, st): run(lab, st) for lab in ("live", "1.5x") for st in STAKES}
print(f"\n   {'':32s} | " + " | ".join(f"{f'{st:g} SOL a copy':>24s}" for st in STAKES))
for lab, name in (("live", "LIVE (take profit %s)" % sorted({f'{s["tp"]:g}x' for s in SLOTS.values()})), ("1.5x", "the old 1.5x, the rest the same")):
    cells = []
    for st in STAKES:
        pd_, _, _, n, _ = L[(lab, st)]; tot = sum(pd_.values()); up = sum(v > 0 for v in pd_.values())
        cells.append(f"{tot:+9.2f} SOL, {up:2d} of {len(pd_)} up")
    print(f"   {name[:32]:32s} | " + " | ".join(f"{c:>24s}" for c in cells))
pd_, ps_, why, n, TK = L[("live", 0.25)]
print(f"   copies: {n:,} (live); sold by " + ", ".join(f"{k} {v / n:.0%}" for k, v in why.most_common()))
print(f"\n   LIVE by day (UTC), SOL at 0.25 / 0.5 / 1:")
for d in days:
    print(f"   {day(d)}  " + "  ".join(f"{L[('live', st)][0].get(d, 0.0):+8.2f}" for st in STAKES))
print(f"\n   LIVE by slot, SOL at 0.25 (copies):")
for w, s in sorted(SLOTS.items(), key=lambda x: x[1]["name"]):
    v, k = ps_.get(w, [0.0, 0]); print(f"   {s['name']}  {w[:8]}  {v:+7.2f}  ({k})")
print("\n   Read it as an upper bound: picked on these days, and at 1 SOL our buy moves the curve more than at the 0.5 SOL the copies were "
      "valued at (this scales them), so 1 SOL is flattered more. The honest forecast is sss find rolling's, on days before each pick.")

# THE FLOATS (Dec 3, the owner: "review if the floats level is too much and free sol"): what each token the slots and qqq pay with is
# used for. The slots' copies as the live replay at 0.25 took them, and how many were already open with the same token when each
# came: a float must hold that many stakes to pay them all (a copy pays down to half its stake from a float, float_min_frac 0.5).
nd = len(days)


def opens(rows):
    """for each copy, how many copies of the same token were still open when it came"""
    ev = sorted(rows, key=lambda x: x[1]); out = []
    for i, (q, t0, t1, v) in enumerate(ev):
        out.append(sum(1 for (_, a, b, _) in ev[:i] if b > t0))
    return out


print(f"\n   THE FLOATS: the {len(SLOTS)} slots' copies (live replay, 0.25 SOL, {nd} days) and qqq's buys, by the token paid in. \"open before\" "
      f"= copies of the same token already open when one came: the float needs (that + 1) x 0.25 SOL to pay it in full, half that at least")
print(f"   {'token':14s} | {'slot copies':>11s} {'a day':>6s} {'SOL':>7s} | {'open before: 0':>14s} {'1':>5s} {'2':>5s} {'3+':>5s} | {'qqq buys':>8s} {'a day':>6s}")
G = collections.defaultdict(list)
for x in TK: G[x[0]].append(x)
QC = collections.Counter(b["q"] for b in QB)
for q in [SOLQ] + FLOATS + sorted(k for k in set(G) | set(QC) if k not in FLOATS and k != SOLQ and k is not None):
    rows = G.get(q, []); ob = collections.Counter(min(o, 3) for o in opens(rows))
    lab = "SOL (plain)" if q == SOLQ else (q[:8] + (" float" if q in FLOATS else ""))
    print(f"   {lab:14s} | {len(rows):11d} {len(rows) / nd:6.1f} {sum(x[3] for x in rows):+7.2f} | {ob[0]:14d} {ob[1]:5d} {ob[2]:5d} {ob[3]:5d} | "
          f"{QC.get(q, 0):8d} {QC.get(q, 0) / nd:6.1f}")
if QQ: print(f"   (qqq: wallet 4's token coins of {QQ.get('min_sol', 1.3)}+ SOL on the tape, each a buy it would try, at {QQ.get('stake_sol')} SOL; "
             f"its own exit is not replayed here. A token not a float is not bought: listed for what a float would add.)")

# BY HOUR (Dec 3, the owner: "when are the busiest hours, have we passed them or not yet"): the slots' copies as the live replay took
# them, by the hour they were bought in, Beirut time (UTC+2, the box's clock), a day on average, with the SOL they made.
print(f"\n   BY HOUR, Beirut time (the box's clock): the {len(SLOTS)} slots' copies a day on average and their SOL over {nd} days, at 0.25")
HB = collections.defaultdict(lambda: [0, 0.0])
for q, t0, t1, v in TK:
    h = int((t0 + 7200) // 3600) % 24; HB[h][0] += 1; HB[h][1] += v
mx = max(x[0] for x in HB.values()) if HB else 1
for h in range(24):
    k, v = HB.get(h, [0, 0.0])
    print(f"   {h:02d}:00-{h:02d}:59  {k / nd:5.1f} a day  {v:+6.2f} SOL  " + "#" * round(30 * k / mx))

# THE HALVES (Dec 4, the owner: "on the tape how much they made first and second half"): each slot's SOL at 0.25 on the first half of
# the saved days and on the second, and the days each was up. In-sample: the list was picked on all these days.
hd = days[len(days) // 2]; d1 = [d for d in days if d < hd]; d2 = [d for d in days if d >= hd]
if not d1: sys.exit(0)   # (one saved day: no halves)
print(f"\n   THE HALVES at 0.25 SOL: first half {day(d1[0])}-{day(d1[-1])} ({len(d1)} days) | second half {day(d2[0])}-{day(d2[-1])} ({len(d2)} days); "
      f"days up in each (days with a copy)")
T1 = T2 = 0.0
for w, s_ in sorted(SLOTS.items(), key=lambda x: x[1]["name"]):
    a = [SD.get((w, d), 0.0) for d in d1]; b = [SD.get((w, d), 0.0) for d in d2]
    u1 = sum(x > 0 for x in a); n1 = sum((w, d) in SD for d in d1); u2 = sum(x > 0 for x in b); n2 = sum((w, d) in SD for d in d2)
    T1 += sum(a); T2 += sum(b)
    print(f"   {s_['name']}  {w[:8]}  {sum(a):+7.2f} ({u1} of {n1} up) | {sum(b):+7.2f} ({u2} of {n2} up)")
print(f"   ALL       {T1:+7.2f} ({sum(sum(SD.get((w, d), 0.0) for w in SLOTS) > 0 for d in d1)} of {len(d1)} days up) | "
      f"{T2:+7.2f} ({sum(sum(SD.get((w, d), 0.0) for w in SLOTS) > 0 for d in d2)} of {len(d2)} days up)")

# THE SHAPE (Dec 4, the owner on p15: "you're sure he's profitable? his wins are so tiny and his losses are far bigger"): each slot's
# copies at 0.25 as the live setting takes them: how often it wins, the average win and loss, how often a loss is -30% or worse, and
# what sold them. A slot whose average win is small and whose -30% losses are not rare lives on a thin margin.
print(f"\n   THE SHAPE at 0.25 SOL (the live setting: take profit {'over our fill' if any(x['fill'] for x in SLOTS.values()) else 'over its price'}, "
      f"cap {min(x['cap'] for x in SLOTS.values()):g}x): copies, won, average win | average loss, losses of -30% or worse, SOL a copy, total; "
      f"sold by take profit / timer / pressure / end")
for w, s_ in sorted(SLOTS.items(), key=lambda x: x[1]["name"]):
    L = SH.get(w, [])
    if not L: print(f"   {s_['name']}  {w[:8]}  no copy"); continue
    v = [x for x, _ in L]; wn = [x for x in v if x > 0]; ls = [x for x in v if x <= 0]; big = sum(x <= -0.3 * 0.25 for x in v)
    wy = collections.Counter(y for _, y in L); n = len(L)
    print(f"   {s_['name']}  {w[:8]}  {n:4d} copies  {len(wn) / n:4.0%} won  avg win {(sum(wn) / len(wn) if wn else 0):+.4f} | avg loss "
          f"{(sum(ls) / len(ls) if ls else 0):+.4f}  -30%+ losses {big:3d} ({big / n:4.0%})  {sum(v) / n:+.4f} a copy  {sum(v):+7.2f}  | "
          + " / ".join(f"{wy.get(k, 0) / n:.0%}" for k in ("take profit", "timer", "sell pressure", "end")))
