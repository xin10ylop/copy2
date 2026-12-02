#!/usr/bin/env python3
# floats.py (`sss floats`): which tokens should we hold as floats, so the coins priced in them become buyable? (Dec 2; the owner:
# "check the floats we need to add". `sss recent`: in 12 hours the token portfolio's wallets made 22 buys in our slice, 5 priced
# in a token our routes reach; qqq reached 4 of wallet 4's 8.) A float is an anchor: a coin priced in a token we hold is
# bought straight from it. For every quote token none of our units has traded through, from the copies the last sss saved (with
# the quote tokens `sss proof` read, quotes.json): the copies it blocks for our units' wallets (each at its own floor and coin
# kind, running and stopped) and for every screened wallet (0.5+ SOL), a day, and how those copies did (the picked exit; qqq's
# exit for wallet 4), on each half of the scored days, without the best 2%.
#   sudo /opt/rugsnipe/rvenv/bin/python -I floats.py /var/lib/rugsnipe-screen/sss [/etc/rugsnipe]
import collections, glob, json, os, pickle, sys, tomllib
import numpy as np

OUT = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
try: QUOTE = json.load(open(os.path.join(OUT, "quotes.json")))
except Exception: print("no quote tokens saved yet: run sss proof first (it reads them from the tape once)"); sys.exit(1)
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
C = S["copies"]; OB = np.array(S["O_best"], float); FL = np.array(S["fl"], bool); STAKE = S["stake"]; BIG = 10 ** 9
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def w4x(c):
    if "w4x" in c: return c["w4x"]   # (the wide screen's joined copies)
    d = c.get("dec") or {}; i = d.get("w4")
    if c["refused"] or i is None: return float(c["vr"][-1]) / STAKE * 100 if not c["refused"] else 0.0
    k = first(c["slr"][i + 1:] >= c["slr"][i] + 1); j = c["nr"] - 1 if k is None else min(i + 1 + k, c["nr"] - 1)
    return float(c["vr"][j]) / STAKE * 100


REACHED = {SOLQ, WSOL}; UNITS = {}; FLOATS = set()
for f in glob.glob(os.path.join(ETC, "long*.toml")):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    FLOATS |= set(cf.get("floats", []))
    if cf.get("copy_wallet"):
        UNITS.setdefault(cf["copy_wallet"], (os.path.basename(f)[:-5], float(cf.get("min_sol", 0.5)), bool(cf.get("copy_token_coins", True))))
    try:
        for l in open(os.path.join(cf.get("state_dir") or "", "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            if not p.get("paper") and p.get("quote_mint"): REACHED.add(p["quote_mint"])
    except OSError: pass
REACHED |= FLOATS
days = sorted({c["day"] for c in C}); half = days[len(days) // 2]; nd = max(1, len(days))


def wo(v):
    v = np.sort(np.asarray(v)); k = max(1, round(0.02 * len(v))); return float(v[:-k].mean()) if len(v) > k else float("nan")


A = collections.defaultdict(list); U = collections.defaultdict(list); Q4 = collections.defaultdict(list)
for i, c in enumerate(C):
    q = QUOTE.get(c["mint"])
    if q is None or q == SOLQ or q in REACHED: continue
    v = float(OB[i])
    if FL[i]: A[q].append((c["day"], v))
    u = UNITS.get(c["wallet"])
    if u and u[2] and c["sol"] >= u[1] - 1e-9:
        U[q].append((u[0], c["day"], v))
        if c["wallet"] == W4: Q4[q].append((c["day"], w4x(c)))
print(f"tokens none of our units has traded through and that are no float ({len(REACHED) - 2} reached or held); the copies they "
      f"block, {nd} scored days; % a copy with the picked exit (qqq's exit for wallet 4), first half | second half, without the best 2%:")
print(f"   {'quote token':44s} | {'our units':>9s} {'a day':>5s} {'mean':>6s} {'1st|2nd half':>13s} {'w/o 2%':>6s} | "
      f"{'qqq':>3s} {'mean':>6s} | {'all screened':>12s} {'mean':>6s} {'1st|2nd half':>13s} {'w/o 2%':>6s} | units")
qs = sorted(set(A) | set(U), key=lambda q: (-len(U.get(q, [])), -len(A.get(q, []))))
for q in qs[:40]:
    u = U.get(q, []); a = A.get(q, []); w = Q4.get(q, [])
    uv = [x[2] for x in u]; av = [x[1] for x in a]
    h = lambda xs, k: (np.mean([x[k] for x in xs if x[k - 1] < half]) if any(x[k - 1] < half for x in xs) else float("nan"),
                       np.mean([x[k] for x in xs if x[k - 1] >= half]) if any(x[k - 1] >= half for x in xs) else float("nan"))
    u1, u2 = h(u, 2); a1, a2 = h(a, 1)
    who = collections.Counter(x[0] for x in u)
    print(f"   {q:44s} | {len(u):9d} {len(u) / nd:5.1f} {np.mean(uv) if uv else float('nan'):+6.1f} {u1:+6.1f}|{u2:+6.1f} {wo(uv) if len(uv) > 10 else float('nan'):+6.1f} | "
          f"{len(w):3d} {np.mean([x[1] for x in w]) if w else float('nan'):+6.1f} | {len(a):12d} {np.mean(av) if av else float('nan'):+6.1f} "
          f"{a1:+6.1f}|{a2:+6.1f} {wo(av) if len(av) > 10 else float('nan'):+6.1f} | " + ", ".join(f"{k} {n}" for k, n in who.most_common(4)))
print("   -> a float is worth adding when its copies are many, positive in both halves and without the best 2%, and the token itself"
      " holds its price (a meme coin as float carries its own price risk)")
