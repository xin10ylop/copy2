#!/usr/bin/env python3
# rugexit.py (`sss rug exit`; Dec 5, the owner: "spotting ruggers with the same pattern after knowing the pattern you make money"). The
# funding run showed the pattern is real and repeats (an operator's pump rate in the first half of the tape predicts his second half,
# rank correlation +0.47) but copying his coins still loses: his own wallets (the dev and the create slot's buyers) sell the pump under a
# block-0 or block-1 entry before any timer or take profit gets out. His method sells INTO the pump because he knows when the operator
# dumps. The tape has every insider's sale: this tests the exit that follows them.
# Insiders = the dev (the wallet that signed the create) and every wallet that bought in the create's slot. Exits, each also capped at
# 600 s and with a take profit first where named:
#   ins1        out after the first sale by an insider (after our entry)
#   insH        out once the insiders have sold half the tokens they bought
#   prior1      out after the first sale by ANY wallet that bought before our entry (at E1: the create slot and the next one's buyers)
#   ...+tp1.5 / +tp2   the same, with a take profit first
# A reaction is not instant: our sale lands in the slot AFTER the insider's sale (`lag 1`, the bot's usual landing), valued at the end of
# that slot (everything sold in it, the insider's dump included, is ahead of us); `lag 0` = in the insider's own slot, an upper bound.
# Same entries (E0 = end of the create slot, E1 = end of the next), stake (0.25 SOL), fees (1.3%) and valuation as rugs.py; the coins are
# rugs.py's regular coins (coins.pkl, Mayhem out). Saves OUT/ins.pkl {mint: {"E0": {exit: (value, how, seconds)}, "E1": ...}}, which
# rugfund.py rank merges into each coin's exits (so `sss rug fund rank EXIT` ranks the operators on it, and "its own exit" can pick it).
#   python3 -I rugexit.py TAPE_DIR OUT_DIR
import collections, datetime as dt, glob, gzip, json, os, pickle, sys, time
import numpy as np

TAPE, OUT = sys.argv[1], sys.argv[2]
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
WIN, ST, FEES, CAP = 600.0, 0.25, 0.013, 600.0
T0 = time.time()
def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", file=sys.stderr, flush=True)

D = pickle.load(open(os.path.join(OUT, "coins.pkl"), "rb"))
AGENT = "BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s"
_aid = {u for u, w in D["wallet"].items() if w == AGENT}
def is_mayhem(c): return bool(c.get("mayhem")) or any(u in _aid for u in c["early"])
KEEP = {c["mint"]: c for c in D["coins"] if not is_mayhem(c) and (c.get("E0") or c.get("E1"))}
prog(f"{len(KEEP):,} regular coins from coins.pkl")
del D

BASE = [("ins1", "ins1", None), ("insH", "insH", None), ("prior1", "prior1", None)]
EXITS = [(f"{n}{'' if tp is None else f'+tp{tp:g}'}/lag{lag}", rule, tp, lag) for n, rule, _ in BASE for tp in (None, 1.5, 2.0) for lag in (1, 0)]


def outcome(R, s0, dev):
    """R: rows (slot, ts, is_buy, user, sol, tok, vtok, vsol). {"E0": {exit: (value, how, s)}, "E1": ...} or None"""
    slot = np.array([r[0] for r in R], np.int64); ts = np.array([r[1] for r in R]); buy = np.array([r[2] for r in R], bool)
    us = [r[3] for r in R]; sol = np.array([r[4] for r in R], float); tok = np.array([r[5] for r in R], float)
    vt = np.array([r[6] for r in R], float); vq = np.array([r[7] for r in R], float)
    ok = (vt > 0) & (vq > 0)
    if ok.sum() < 2: return None
    idx = np.flatnonzero(ok); slot, ts, buy, sol, tok, vt, vq = slot[idx], ts[idx], buy[idx], sol[idx], tok[idx], vt[idx], vq[idx]; us = [us[i] for i in idx]
    K = vt * vq; n = len(vt)
    ins = {dev} | {us[i] for i in range(n) if slot[i] == s0 and buy[i]}
    out = {}
    for lab, last_slot in (("E0", s0), ("E1", s0 + 1)):
        je = int(np.searchsorted(slot, last_slot, "right")) - 1
        if je < 0 or je >= n - 1: out[lab] = None; continue
        f = 0.0125; q = ST * 1e9 / (1 + f); v0 = vt[je]; H = v0 - K[je] / (K[je] / v0 + q)
        s = slice(je, None); vts = vt[s]; Ks = K[s]; t = ts[s] - ts[je]; sl = slot[s]; m = len(vts)
        v = np.where(vts > H, Ks / (vts - H) - Ks / vts, 0.0) * (1 - f) / (q * (1 + f)) - 1 - FEES
        endof = lambda sl_: int(np.searchsorted(sl, sl_, "right")) - 1     # the last row (relative) in slot sl_ or before
        vend = v[np.searchsorted(sl, sl, "right") - 1]                       # a take profit or the cap sells at the end of its row's slot, as rugs.py
        # the triggers, relative to je: the first insider sale, the row where the insiders' sold tokens reach half their bought, the
        # first sale by a wallet that bought at or before our entry
        prior = {us[i] for i in range(je + 1) if buy[i]}
        bought = sum(tok[i] for i in range(n) if buy[i] and us[i] in ins)
        sold = sum(tok[i] for i in range(je + 1) if not buy[i] and us[i] in ins)
        trig = {"ins1": None, "insH": None, "prior1": None}
        for k in range(1, m):
            i = je + k
            if buy[i]: continue
            if us[i] in ins:
                if trig["ins1"] is None: trig["ins1"] = k
                sold += tok[i]
                if trig["insH"] is None and bought > 0 and sold >= 0.5 * bought: trig["insH"] = k
            if trig["prior1"] is None and us[i] in prior: trig["prior1"] = k
            if all(x is not None for x in trig.values()): break
        if trig["insH"] is None and bought > 0 and sold >= 0.5 * bought: trig["insH"] = 1   # half sold already before our entry
        res = {}
        for name, rule, tp, lag in EXITS:
            k = None
            if tp is not None:
                hit = np.flatnonzero((np.arange(m) >= 1) & (v >= tp - 1) & (t <= CAP))
                if len(hit): k = ("tp", endof(sl[int(hit[0])]))
            g = trig[rule]
            if g is not None and t[g] <= CAP:
                j = endof(sl[g] + lag)
                if k is None or j < k[1]: k = (rule, j)
            if k is None:
                j = int(np.searchsorted(t, CAP, "right")) - 1; k = ("time", endof(sl[max(j, 0)]))
            res[name] = (float(v[k[1]]), k[0], float(t[k[1]]))
        out[lab] = res
    return out


files = sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))
ACT = {}; RES = {}; n = 0
def finish(m):
    a = ACT.pop(m)
    r = outcome(a["R"], a["slot"], a["dev"]) if a["R"] else None
    if r: RES[m] = r
for f in files:
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                n += 1
                if n % 10_000_000 == 0: prog(f"{n:,} lines, {len(RES):,} coins done, {len(ACT):,} open")
                if '"mint"' not in l: continue
                try: r = json.loads(l)
                except Exception: continue
                k = r.get("k"); m = r.get("mint"); t = float(r.get("ts") or 0)
                if n % 200_000 == 0 and t:
                    for mm in [mm for mm, aa in ACT.items() if t - aa["ts"] > WIN + 5]: finish(mm)
                if k == "c":
                    if m in KEEP: ACT[m] = dict(slot=int(r.get("slot") or 0), ts=t, dev=r.get("user") or r.get("creator") or "", R=[])
                    continue
                if k != "t": continue
                a = ACT.get(m)
                if a is None: continue
                if t - a["ts"] > WIN: finish(m); continue
                a["R"].append((int(r.get("slot") or 0), t, bool(r.get("is_buy")), r.get("user") or "", float(r.get("sol") or 0),
                               float(r.get("tok") or 0), float(r.get("vtok") or 0), float(r.get("vsol") or 0)))
    except (EOFError, OSError): continue
for mm in list(ACT): finish(mm)
prog(f"done: {n:,} lines, {len(RES):,} coins")
with open(os.path.join(OUT, "ins.pkl"), "wb") as fh: pickle.dump(dict(res=RES, exits=[e[0] for e in EXITS]), fh)

# ---- the report: every exit on every regular coin, on the bundled coins, and on the coins of the devs funded seconds before (if known)
F = {}
if os.path.exists(os.path.join(OUT, "fund.jsonl")):
    for ln in open(os.path.join(OUT, "fund.jsonl")):
        try: x = json.loads(ln); F[x["w"]] = x
        except ValueError: pass
day = lambda t: int(t // 86400)
DAYS = sorted({day(KEEP[m]["ts"]) for m in RES}); mid = DAYS[len(DAYS) // 2]
utc = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
DV = lambda c: c.get("dev") or c["creator"]
GROUPS = [("every regular coin", lambda c: True), ("bundled (3+ buys in the create slot)", lambda c: c["b0_n"] >= 3),
          ("dev buy 3.3-3.6 SOL, bundle 5+ (the family)", lambda c: 3.3 <= c["dev_sol"] < 3.6 and c["b0_n"] >= 5),
          ("dev funded under 60 s before the create", lambda c: F.get(DV(c), {}).get("ts") and 0 <= c["ts"] - F[DV(c)]["ts"] < 60),
          ("dev funded under 60 s, bundled 3+", lambda c: c["b0_n"] >= 3 and F.get(DV(c), {}).get("ts") and 0 <= c["ts"] - F[DV(c)]["ts"] < 60)]
OLD = ["tp2/na150", "t10s", "tp1.5/na150"]
print(f"THE INSIDERS' SALE AS THE EXIT (rugexit.py): {len(RES):,} regular coins, 0.25 SOL a copy, 1.3% fees, % a copy (half 1 | half 2, split "
      f"{utc(mid)}; days up of {len(DAYS)}). Insiders = the dev and the create slot's buyers; lag 1 = our sale lands the slot after theirs "
      f"(the bot's usual), lag 0 = in their own slot (an upper bound). The old exits for comparison.")
for gname, gf in GROUPS:
    X = [(m, KEEP[m]) for m in RES if gf(KEEP[m])]
    if len(X) < 50: continue
    for lab in ("E0", "E1"):
        Y = [(m, c, RES[m][lab], c.get(lab)) for m, c in X if RES[m].get(lab) and c.get(lab)]
        print(f"\n   {gname}, {lab}: {len(Y):,} coins")
        rows = [(e[0], lambda y, e=e[0]: y[2][e][0]) for e in EXITS] + [(f"(old) {o}", lambda y, o=o: y[3]["res"][o][0]) for o in OLD if Y and o in Y[0][3]["res"]]
        for name, get in rows:
            v = np.array([get(y) for y in Y]); h1 = np.array([get(y) for y in Y if day(y[1]["ts"]) < mid]); h2 = np.array([get(y) for y in Y if day(y[1]["ts"]) >= mid])
            byd = collections.defaultdict(float)
            for y in Y: byd[day(y[1]["ts"])] += get(y)
            print(f"      {name:24s} {v.mean() * 100:+6.1f}% ({v.sum() * ST:+9.2f} SOL), won {np.mean(v > 0) * 100:3.0f}% | "
                  f"{h1.mean() * 100 if len(h1) else float('nan'):+6.1f}% | {h2.mean() * 100 if len(h2) else float('nan'):+6.1f}% | "
                  f"{sum(x > 0 for x in byd.values())} of {len(byd)} days up")
print("\n   READ IT: an exit that follows the insiders pays only if a lag-1 line is positive at E1 (or at E0, which needs block-0 landing) "
      "in BOTH halves on a group with hundreds of coins; lag 0 is the bound no bot reaches. Then `sss rug fund rank EXIT` ranks the operators on it.")
