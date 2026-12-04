#!/usr/bin/env python3
# scale.py (`sss find rolling scale`; Dec 4, the owner: "what if we copy hundreds, and accumulate small tp, 1.2 ... think deeply"): how far
# down the ranking does the edge reach? On every part's rolling.json (no tape): each test day the wallets ranked on the days before it
# only (days up, then SOL without the best 5; or SOL without the best 5 alone), the list kept 1 or 3 days (every start averaged), and
# for each band of the ranking (1-10, 11-20, 21-50, 51-100, 101-200, 201-400) what its wallets made that day: SOL a wallet a day, the
# share of wallet-days up, and the copies a day. The top N's total is the bands added up. Against the same number at random.
# NOT counted: the units skip each other's coins (two of our wallets on one coin = one copy), so a wide list's total is an upper bound;
# a wallet the bot cannot see (another key signs its buys, p15) counts here as if it could.
#   python3 -I scale.py FIND_DIR [EXIT]       (EXIT: t1.2/120+p by default)
import glob, json, os, sys

F = sys.argv[1]; EXK = sys.argv[2] if len(sys.argv) > 2 else "t1.2/120+p"; W = {}; STAKE = 0.25
for f in sorted(glob.glob(os.path.join(F, "part_*", os.environ.get("RJ", "rolling.json")))):
    try: d = json.load(open(f)); W.update(d["wallets"]); STAKE = d.get("stake", STAKE)
    except Exception: pass
if not W: sys.exit("no part has rolling.json yet: sss find rolling")
START, MINC = 4, 20
# (Dec 5, OWNPOS=1: a wallet is ranked on a test day only if it made money ITSELF on the days before it (its own SOL on its coins,
# rolling.json's "own"): the rich list's rule without the look at the test days; for `sss find clean`, whose list keeps every wallet)
OWNPOS = os.environ.get("OWNPOS") == "1"
# (Dec 5, the owner: "a wallet that made 1 sol is not worth": OWNMINS="0,1,5,20" adds a short table at the end, the top 10 / 20 with
# "made at least X SOL itself on the days before" (its own SOL on the coins it bought of 0.5+ in our routes, within each copy's 30 min:
# rolling.json's "own", a near measure of its own result, not its whole wallet), X = each value; nothing seen after the day)
OWNMINS = [float(x) for x in os.environ.get("OWNMINS", "").split(",") if x.strip()]


# (Dec 5, the owner: "something is wrong, we don't even have 10 wallets and you're saying these are the ones that make money": the
# bands counted twins and trios (one trader, several wallets, the same coins at the same second) as separate wallets, and our slots
# skip each other's coins, so a trader is copied once. DEDUP=1: each day's ranking with every likely twin of a wallet already above it
# dropped, so a band is N DIFFERENT traders. Likely one trader = on the days before the test day, coins a day within 20% on every day
# either bought (4+ days) and copy SOL a day correlated 0.9+ (pick.py's rule, here without looking past the day))
DEDUP = os.environ.get("DEDUP") == "1"
import math
TW = {}


def twin(a, b, D):
    k = (min(a, b), max(a, b), D)
    if k in TW: return TW[k]
    ra, rb = W[a], W[b]
    da = {int(d): n for d, n in (ra.get("coins") or {}).items() if n and int(d) < D}
    db = {int(d): n for d, n in (rb.get("coins") or {}).items() if n and int(d) < D}
    ok = False
    if set(da) == set(db) and len(da) >= 4 and all(abs(da[d] - db[d]) <= 0.2 * max(da[d], db[d]) for d in da):
        ea, eb = ra["ex"].get(EXK) or {}, rb["ex"].get(EXK) or {}
        ks = sorted(d for d in da if ea.get(str(d)) and eb.get(str(d)))
        if len(ks) >= 4:
            xa = [sum(ea[str(d)]) for d in ks]; xb = [sum(eb[str(d)]) for d in ks]; ma = sum(xa) / len(xa); mb = sum(xb) / len(xb)
            va = math.sqrt(sum((v - ma) ** 2 for v in xa)); vb = math.sqrt(sum((v - mb) ** 2 for v in xb))
            ok = va > 0 and vb > 0 and sum((p - ma) * (q - mb) for p, q in zip(xa, xb)) / (va * vb) >= 0.9
    TW[k] = ok; return ok


def own_before(r, D):
    return sum(x[0] for d, x in (r.get("own") or {}).items() if int(d) < D)


# (and the owner: "and be consistent": the wallet ITSELF up on 60%+ of its days before the test day, 3+ days with a result)
OWNUP = float(os.environ.get("OWNUP", 0.6))


def own_up(r, D):
    per = [x[0] for d, x in (r.get("own") or {}).items() if int(d) < D and x[1] > 0]
    return sum(v > 0 for v in per) / len(per) if len(per) >= 3 else None
days = sorted({int(d) for r in W.values() for D in r["ex"].values() for d in D}); test = days[START:]; nT = len(test)
BANDS = [(1, 10), (11, 20), (21, 50), (51, 100), (101, 200), (201, 400)]
FC = {}


def ranked(D, rank, omin=None, cons=False):
    if (D, rank, omin, cons) in FC: return FC[(D, rank, omin, cons)]
    o = []
    for w, r in W.items():
        ex = r["ex"].get(EXK) or {}
        vals = [v for d, L in ex.items() if int(d) < D for v in L]
        if len(vals) < MINC: continue
        if OWNPOS and own_before(r, D) <= 0: continue
        if omin is not None and own_before(r, D) < omin: continue
        if cons and ((own_up(r, D) or 0) < OWNUP): continue
        s = sorted(vals); per = [sum(L) for d, L in ex.items() if int(d) < D and L]
        wo5 = sum(s[:-5]); dup = sum(x > 0 for x in per) / len(per) if len(per) >= 3 else None
        if rank == "dup" and dup is None: continue
        o.append((w, (dup, wo5) if rank == "dup" else wo5))
    o.sort(key=lambda x: x[1], reverse=True); L = [w for w, _ in o]
    if DEDUP:   # (the first 400 different traders: the bands go no deeper)
        out = []
        for w in L:
            if len(out) >= 400: break
            if not any(twin(w, v, D) for v in out): out.append(w)
        L = out
    FC[(D, rank, omin, cons)] = L; return L


def day_of(w, D):
    L = (W[w]["ex"].get(EXK) or {}).get(str(D), []); return sum(L), len(L)


print(f"HOW FAR DOWN THE RANKING THE EDGE REACHES: exit {EXK}, {len(W)} wallets" + (", EACH TRADER ONCE (DEDUP: a likely twin of a wallet above it dropped)" if DEDUP else "") + (", ranked only if up themselves on the days before" if OWNPOS else "") + f", {nT} test days, {STAKE:g} SOL a copy, one copy at a time each, "
      f"the full round trip charged. Each test day the wallets ranked on the days BEFORE it only. Per band of the ranking: SOL a wallet a day, "
      f"days up (the band's total that day), copies a wallet a day. A band carries an edge while its SOL a wallet a day stays clearly over random's.")
for rank, lab in (("dup", "days up, then SOL without the best 5"), ("wo5", "SOL without the best 5")):
    for K in (1, 3):
        print(f"\n   ranked by {lab}, the list kept {K} day{'s' if K > 1 else ''}:")
        print(f"   {'band':>9s} | {'SOL a wallet a day':>18s} | {f'band SOL, {nT} days':>16s} | {'days up':>7s} | {'copies a wallet a day':>21s} | {'top N total SOL':>15s}")
        cum = 0.0
        for lo, hi in BANDS:
            S = [0.0] * nT; n_ = 0; c_ = 0
            for ph in range(K):
                p = []
                for i, D in enumerate(test):
                    if i == 0 or i % K == ph % K: p = ranked(D, rank)[lo - 1:hi]
                    for w in p:
                        s, c = day_of(w, D); S[i] += s / K; c_ += c / K
                    n_ += len(p) / K
            if n_ == 0: print(f"   {f'{lo}-{hi}':>9s} | no wallet"); continue
            tot = sum(S); cum += tot
            print(f"   {f'{lo}-{hi}':>9s} | {tot / n_:+18.4f} | {tot:+16.2f} | {sum(x > 0 for x in S):3d} of {nT} | {c_ / n_:21.1f} | {cum:+15.2f}")
# random: the average eligible wallet a day (the same for every band; every eligible wallet, not the DEDUP list's first 400)
a = []; c = []; DEDUP = False; FC.clear()
for D in test:
    ws = ranked(D, "wo5")
    if ws:
        a.append(sum(day_of(w, D)[0] for w in ws) / len(ws)); c.append(sum(day_of(w, D)[1] for w in ws) / len(ws))
print(f"\n   AT RANDOM (any eligible wallet): {sum(a) / len(a):+.4f} SOL a wallet a day, {sum(x > 0 for x in a)} of {len(a)} days up, "
      f"{sum(c) / len(c):.1f} copies a wallet a day")
print("   READ IT: the edge reaches as far as the bands stay positive on most days. The top N total is an upper bound (our units skip each "
      "other's coins, and this counts wallets the bot cannot see). A wide list needs one bot process for all its wallets (one feed), not one each.")

if OWNMINS:
    print(f"\n   MADE AT LEAST X SOL ITSELF ON THE DAYS BEFORE (OWNMINS), and CONSISTENT: up itself on {OWNUP:.0%}+ of its days before "
          f"(3+ days). Only those wallets ranked, the list kept 3 days (the slots' re-rank); SOL over the {nT} test days, days up, and how "
          f"many wallets passed the filter a test day (average). Nothing seen after the day.")
    print(f"   {'made itself':>12s} | {'consistent':>10s} | {'ranking':>10s} | {'top 10 SOL':>10s} | {'up':>6s} | {'top 20 SOL':>10s} | {'up':>6s} | {'wallets a day':>13s}")
    K = 3
    for om in [None] + OWNMINS:
        for cons in (False, True):
            for rank, lab in (("dup", "days up"), ("wo5", "w/o best 5")):
                out = []
                for n in (10, 20):
                    S = [0.0] * nT
                    for ph in range(K):
                        p = []
                        for i, D in enumerate(test):
                            if i == 0 or i % K == ph % K: p = ranked(D, rank, om, cons)[:n]
                            S[i] += sum(day_of(w, D)[0] for w in p) / K
                    out.append(S)
                el = sum(len(ranked(D, rank, om, cons)) for D in test) / nT
                f_ = "any" if om is None else f">= {om:g} SOL"
                print(f"   {f_:>12s} | {'yes' if cons else '-':>10s} | {lab:>10s} | {sum(out[0]):+10.2f} | {sum(x > 0 for x in out[0]):2d} of {nT} | "
                      f"{sum(out[1]):+10.2f} | {sum(x > 0 for x in out[1]):2d} of {nT} | {el:13.0f}")
