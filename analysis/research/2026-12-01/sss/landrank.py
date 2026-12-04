#!/usr/bin/env python3
# landrank.py (`sss find clean landall`; Dec 5, the owner: "find the solution ... we found edge with the top 10"): the edge the rolling
# test found was at the END of the wallet's slot; our buy lands a slot later, and there the 1.2x / 120 s scalp keeps +0.3 to +12 SOL
# of its +13 to +30 (top 10 traders, 10 unseen days, 0.25 SOL). Which exit and which coins still pay at the price we really get?
# Reads every part's rolling_land.json (rolling.py LANDALL=1: 6 exits x cap 1.15 / 1.5x x all / token / SOL coins, landed first or
# last in the next slot). For each: every test day the wallets ranked on the days before it only (days up then SOL without the best
# 5, or SOL without the best 5 alone), a likely twin of a wallet above it dropped, the top 10 traders scored that day, the list kept
# 1 or 3 days (every start averaged). One line per setting: the four cells at land1, the four at landslot, SOL and days up.
# HOW TO READ IT: 72 settings are tried, so the best line alone is luck. A setting counts only if its line is positive in ALL EIGHT
# cells with most days up, and its neighbours (the other cap, the other landing) agree.
#   python3 -I landrank.py FIND_DIR [N]
import collections, glob, json, math, os, sys

F = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 10; W = {}; STAKE = 0.25
for f in sorted(glob.glob(os.path.join(F, "part_*", os.environ.get("RJ", "rolling_land.json")))):
    try: d = json.load(open(f)); W.update(d["wallets"]); STAKE = d.get("stake", STAKE)
    except Exception: pass
if not W: sys.exit("no part has rolling_land.json yet: sss find clean landall")
START, MINC = 4, 20
KEYS = sorted({k for r in W.values() for k in r["ex"]})
days = sorted({int(d) for r in W.values() for D in r["ex"].values() for d in D}); test = days[START:]; nT = len(test)
CN = {w: {int(d): n for d, n in (r.get("coins") or {}).items() if n} for w, r in W.items()}


def twin(a, b, D, k):
    da = {d: n for d, n in CN[a].items() if d < D}; db = {d: n for d, n in CN[b].items() if d < D}
    if set(da) != set(db) or len(da) < 4 or any(abs(da[d] - db[d]) > 0.2 * max(da[d], db[d]) for d in da): return False
    ea, eb = W[a]["ex"].get(k) or {}, W[b]["ex"].get(k) or {}
    ks = sorted(d for d in da if ea.get(str(d)) and eb.get(str(d)))
    if len(ks) < 4: return False
    xa = [sum(ea[str(d)]) for d in ks]; xb = [sum(eb[str(d)]) for d in ks]; ma = sum(xa) / len(xa); mb = sum(xb) / len(xb)
    va = math.sqrt(sum((v - ma) ** 2 for v in xa)); vb = math.sqrt(sum((v - mb) ** 2 for v in xb))
    return va > 0 and vb > 0 and sum((p - ma) * (q - mb) for p, q in zip(xa, xb)) / (va * vb) >= 0.9


def top(k, D, rank):
    o = []
    for w, r in W.items():
        ex = r["ex"].get(k) or {}
        vals = [v for d, L in ex.items() if int(d) < D for v in L]
        if len(vals) < MINC: continue
        s = sorted(vals); per = [sum(L) for d, L in ex.items() if int(d) < D and L]
        wo5 = sum(s[:-5]); dup = sum(x > 0 for x in per) / len(per) if len(per) >= 3 else None
        if rank == "dup" and dup is None: continue
        o.append((w, (dup, wo5) if rank == "dup" else wo5))
    o.sort(key=lambda x: x[1], reverse=True); out = []
    for w, _ in o:
        if len(out) >= N: break
        if not any(twin(w, v, D, k) for v in out): out.append(w)
    return out


TPC = {}


def cell(k, rank, K):
    if (k, rank) not in TPC: TPC[(k, rank)] = {D: top(k, D, rank) for D in test}
    TP = TPC[(k, rank)]; S = [0.0] * nT; c_ = 0
    for ph in range(K):
        p = []
        for i, D in enumerate(test):
            if i == 0 or i % K == ph % K: p = TP[D]
            for w in p:
                L = (W[w]["ex"].get(k) or {}).get(str(D), []); S[i] += sum(L) / K; c_ += len(L) / K
    return sum(S), sum(x > 0 for x in S), c_ / nT


print(f"THE EXITS AT THE PRICE WE LAND AT: the top {N} traders (each once), {len(W)} wallets, {nT} test days, {STAKE:g} SOL a copy, one copy at a "
      f"time, the full round trip charged; each test day the wallets ranked on the days before it only. Cells: SOL over the {nT} days "
      f"(days up). d1 / d3 = ranked by days up, the list kept 1 / 3 days; w1 / w3 = ranked by SOL without the best 5. land1 = our buy "
      f"after the first trade of the next slot, landslot = after its last. qqq / std / run: take profit over ITS price (as qqq runs); "
      f"tX: +X over OUR fill (as the slots run). ALL8 = positive in all eight cells.")
ROWS = []
base = sorted({k.rsplit("|", 1)[0] for k in KEYS})
for b in base:
    cells = {}
    for md in ("land1", "landslot"):
        k = f"{b}|{md}"
        if k not in KEYS: continue
        for rank, K, lab in (("dup", 1, "d1"), ("dup", 3, "d3"), ("wo5", 1, "w1"), ("wo5", 3, "w3")):
            cells[(md, lab)] = cell(k, rank, K)
    if len(cells) < 8: continue
    ROWS.append((b, cells))
    print(f"   done {b}", file=sys.stderr, flush=True)
ROWS.sort(key=lambda r: (-sum(1 for v in r[1].values() if v[0] > 0), -min(v[0] for v in r[1].values())))
hd = "  ".join(f"{lab:>12s}" for lab in ("d1", "d3", "w1", "w3"))
print(f"\n   {'exit | cap | coins':28s} | land1: {hd} | landslot: {hd} | copies a day | ALL8")
for b, c in ROWS:
    f_ = lambda md: "  ".join(f"{c[(md, lab)][0]:+7.2f} ({c[(md, lab)][1]:2d})" for lab in ("d1", "d3", "w1", "w3"))
    all8 = all(v[0] > 0 for v in c.values())
    print(f"   {b:28s} | {'':6s} {f_('land1')} | {'':9s} {f_('landslot')} | {c[('land1', 'w3')][2]:12.1f} | {'YES' if all8 else ''}")
ok = [b for b, c in ROWS if all(v[0] > 0 for v in c.values()) and sum(v[1] for v in c.values()) >= 8 * 0.6 * nT]
print(f"\n   POSITIVE IN ALL EIGHT CELLS WITH 60%+ OF THE DAYS UP ON AVERAGE: " + (", ".join(ok) if ok else "none"))
print("   A setting on this line is a candidate for the slots only if the same exit holds at the other cap or coin kind too (one line "
      "alone out of 36 is luck). None = no exit tested pays at the price we land at: the edge is in the slot we lose.")
