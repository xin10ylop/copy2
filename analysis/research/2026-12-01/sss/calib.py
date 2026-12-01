#!/usr/bin/env python3
# calib.py: why does the tape replay wallet 4 with qqq's own exit at about 0% a copy while qqq made +12.9 SOL on 100 real trades?
# (Dec 1; the owner: "fucking impossible something is wrong ... cant you spot where it is wrong?") Two possible causes, told apart
# here from the copies the last `sss` saved (copies.pkl, a minute, no tape read):
#   A. the replay is wrong: on the SAME coins qqq traded, the tape's copy sold by qqq's rules (as sss simulates them) is far under
#      live, while the tape's value at the bot's own sale time is near live (the valuation right, the simulated exit wrong);
#   B. qqq trades a better subset: the tape copies of wallet 4 that qqq did NOT trade replay much worse than those it traded, and
#      the reason it did not (a coin kind it does not copy, full at max_open, not running, refused over its premium).
# The answer (Dec 1 evening): A held (live +17.1, the tape at the bot's sale +11.8, the replay +9.9 on 102 coins; the replayed exit
# matched the bot's own reason on most); B: sss had counted wallet 4's SOL-priced coins, which qqq never copies.
#   sudo /opt/rugsnipe/rvenv/bin/python -I calib.py /var/lib/rugsnipe-screen/sss /etc/rugsnipe/long.toml [N]
import collections, datetime as dt, json, os, pickle, sys, tomllib
import numpy as np

OUT, CFG = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 25
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
STAKE = S["stake"]; BIG = 10 ** 9
cf = tomllib.load(open(CFG, "rb")); W = cf["copy_wallet"]; SD = cf.get("state_dir"); FL = float(cf.get("min_sol", 0.5))
MAXO = int(cf.get("max_open", 3))
cops = [c for c in S["copies"] if c.get("wallet") == W and c.get("mint")]
if not cops: print(f"no copies of {W[:8]} in {OUT}/copies.pkl"); sys.exit(1)
fcops = [c for c in cops if c["sol"] >= FL - 1e-9]
if not any("dec" in c for c in cops if not c["refused"]):
    print("the last sss saved its copies without the exits' decisions (it is older than this check): run sss once more, then sss check"); sys.exit(1)
# the coin kind (Dec 1: sss took a unit with no copy_sol_coins key for one that copies SOL coins; the bot's default is off, and
# qqq never set it): from the copies, or, for copies saved before sss kept it, from the tape (the copied wallet's buys, a few minutes)
SOLQ = "11111111111111111111111111111111"
CSOL, CTOK = bool(cf.get("copy_sol_coins", False)), bool(cf.get("copy_token_coins", True))
if any("solcoin" not in c for c in cops):
    import glob, gzip
    want = {c["mint"] for c in cops}; kind = {}
    print(f"(reading each coin's quote from the tape: {W[:8]}'s buys, a few minutes)", flush=True)
    for f in sorted(glob.glob(os.path.join(os.environ.get("TAPE", "/var/lib/rugsnipe-tape"), "tape_*.jsonl*"))):
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt") as fh:
                for l in fh:
                    if W not in l: continue
                    try: r = json.loads(l)
                    except Exception: continue
                    if r.get("user") == W and r.get("mint") in want and r.get("quote_mint") and r["mint"] not in kind:
                        kind[r["mint"]] = r["quote_mint"] == SOLQ
        except (EOFError, OSError): pass
    for c in cops: c["solcoin"] = kind.get(c["mint"])
kname = lambda c: "?" if c.get("solcoin") is None else ("SOL coin" if c["solcoin"] else "token coin")
copied_kind = lambda c: c.get("solcoin") is None or (CSOL if c["solcoin"] else CTOK)


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def exec_(c, i):
    if i is None: return BIG
    k = first(c["slr"][i + 1:] >= c["slr"][i] + 1); return c["nr"] - 1 if k is None else i + 1 + k


def sim(c):
    """qqq's exit as sss simulates it: the index sold at, the rule, and its value % of the stake"""
    d = c["dec"]; pr, ar = c["pr"], c["ar"]; pk = np.maximum.accumulate(pr)
    newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    rules = dict(tp4=first(pr >= 4.0), t600=first(ar >= 600), stall=first((pk >= c["prem"]) & (ar - lasthi >= 180)),
                 trail=first((pk >= 1.5) & (pr <= 0.6 * pk)))
    fi = d.get("its")
    if fi is not None and 30 <= ar[fi] < 290 and pr[fi] < 1.5: rules["its"] = fi
    w4 = d.get("w4")
    if w4 is None: return c["nr"] - 1, "path end", float(c["vr"][-1]) / STAKE * 100
    why = next((k for k, v in rules.items() if v == w4), "pressure")
    i = min(exec_(c, w4), c["nr"] - 1); return i, why, float(c["vr"][i]) / STAKE * 100


rows = [json.loads(l) for l in open(os.path.join(SD, "closed.jsonl")) if l.strip()]
real = [p for p in rows if not p.get("paper") and not p.get("dropped") and p.get("closed_ms") and p.get("leg") != "dip"]
bym = {p["mint"]: p for p in real}
t0, t1 = min(c["t"] for c in cops), max(c["t"] for c in cops)
for p in real: p.setdefault("seen_ms", p["closed_ms"])
inwin = [p for p in real if t0 - 60 <= p["seen_ms"] / 1000 <= t1 + 60]
spans = sorted((p["seen_ms"] / 1000, (p.get("closed_ms") or p["seen_ms"]) / 1000) for p in real)
first_live = spans[0][0] if spans else 0

# ---- A. the same coins: live, the tape at the bot's own sale time, the tape with qqq's exit simulated
M = []
for c in cops:
    p = bym.get(c["mint"])
    if p is None or c["refused"]: continue
    stake = (p.get("stake_lamports") or 0) / 1e9 or STAKE; net = (p.get("net_lamports") or 0) / 1e9
    te = (p.get("sell_sent_ms") or p["closed_ms"]) / 1000
    ie = first(c["t"] + c["ar"] >= te); ie = c["nr"] - 1 if ie is None else min(ie + 1, c["nr"] - 1)
    i, why, v = sim(c)
    M.append(dict(c=c, p=p, live=net / stake * 100, at_bot=float(c["vr"][ie]) / STAKE * 100, simv=v, why=why, held_b=te - c["t"],
                  held_s=float(c["ar"][i]), rb=str(p.get("reason") or "?"), pkb=float(np.max(c["pr"][:max(1, ie + 1)])) / c["prem"],
                  pks=float(np.max(c["pr"][:i + 1])) / c["prem"]))
print(f"{CFG}: wallet {W[:8]}, its buys of {FL}+ SOL; the tape's copies {dt.datetime.fromtimestamp(t0, dt.timezone.utc):%m-%d %H:%M} "
      f"to {dt.datetime.fromtimestamp(t1, dt.timezone.utc):%m-%d %H:%M} UTC (the days sss scored); {len(inwin)} real trades in that time")
if M:
    mean = lambda k: np.mean([m[k] for m in M])
    print(f"\nA. the {len(M)} coins qqq traded, % a trade (mean; the median in brackets):")
    for lab, k in (("live (the bot's real result)", "live"), ("the tape's copy sold when the bot sold", "at_bot"),
                   ("the tape's copy sold by qqq's rules as sss simulates them", "simv")):
        print(f"   {lab:58s} {mean(k):+7.1f}  ({np.median([m[k] for m in M]):+6.1f})")
    print("   -> if the first two are close and the third is far under them, the replay's EXIT is wrong (the valuation is right);")
    print("      if all three are close, the replay is right on these coins, and the gap is in which coins qqq traded (B).")
    cnt = collections.Counter((m["rb"], m["why"]) for m in M)
    print("   the bot's exit -> the simulated exit, trades: " + ", ".join(f"{a} -> {b} {n}" for (a, b), n in cnt.most_common(12)))
    print(f"\n   the {min(N, len(M))} biggest gaps (the simulated exit against the bot's own sale on the tape), UTC:")
    print(f"   {'bought':11s} {'coin':8s} | {'bot exit':10s} {'held':>6s} {'peak':>6s} {'live':>7s} {'tape':>7s} | {'sim exit':10s} {'held':>6s} {'peak':>6s} {'sim':>7s}")
    for m in sorted(M, key=lambda m: -abs(m["simv"] - m["at_bot"]))[:N]:
        print(f"   {dt.datetime.fromtimestamp(m['c']['t'], dt.timezone.utc):%m-%d %H:%M} {m['c']['mint'][:8]} | {m['rb'][:10]:10s} {m['held_b']:5.0f}s "
              f"{m['pkb']:5.2f}x {m['live']:+6.1f}% {m['at_bot']:+6.1f}% | {m['why'][:10]:10s} {m['held_s']:5.0f}s {m['pks']:5.2f}x {m['simv']:+6.1f}%")

# ---- B. the copies qqq did not trade, and why not
mm = {m["c"]["mint"] for m in M}
rest = [c for c in fcops if c["mint"] not in mm]


def why_not(c):
    if not copied_kind(c): return f"a {kname(c)}: this unit does not copy them (copy_{'sol' if c['solcoin'] else 'token'}_coins off)"
    if c["refused"]: return "refused (over its premium)"
    if c["t"] < first_live: return "before qqq's first trade on record"
    n_open = sum(1 for a, b in spans if a <= c["t"] < b)
    if n_open >= MAXO: return f"qqq full ({MAXO} open)"
    return "qqq free: skipped or missed (a route, a float, unvalued, stopped, a gap)"


G = collections.defaultdict(list)
for c in rest: G[why_not(c)].append(sim(c)[2] if not c["refused"] else 0.0)
tr = [sim(c)[2] for c in fcops if c["mint"] in mm and not c["refused"]]
trk = collections.Counter(kname(c) for c in fcops if c["mint"] in mm)
print(f"\nB. wallet 4's {len(fcops)} buys of {FL}+ SOL on the tape's scored days, with qqq's exit simulated, % a copy:")
print(f"   {'traded by qqq (' + ', '.join(f'{k} {v}' for k, v in trk.items()) + ')':72s} {len(tr):5d} copies {np.mean(tr) if tr else float('nan'):+7.1f}")
for k, v in sorted(G.items(), key=lambda kv: -len(kv[1])):
    print(f"   {'not traded: ' + k:72s} {len(v):5d} copies {np.mean(v):+7.1f}")
for lab, f_ in (("all its token coins", lambda c: c.get("solcoin") is False), ("all its SOL coins", lambda c: c.get("solcoin") is True)):
    v = [sim(c)[2] for c in fcops if f_(c) and not c["refused"]]
    if v: print(f"   {lab:72s} {len(v):5d} copies {np.mean(v):+7.1f}")
print("   -> if 'traded by qqq' is far over the rest, qqq trades a better subset; the lines say why it skipped the others.")
lu = [p for p in inwin if p["mint"] not in mm]
print(f"\n   real trades in the scored time with no tape copy: {len(lu)}, {sum((p.get('net_lamports') or 0) for p in lu) / 1e9:+.4f} SOL "
      f"(a coin off the pump curve, its copy dropped for too few trades after our buy, or a buy the tape did not see)")
