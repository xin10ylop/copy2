#!/usr/bin/env python3
# land.py (`sss land [unit]`): does the bot land live as the tape says? (Dec 3; the owner: "make sure we are landing live is like in
# the tape"). For each running unit, every real closed trade the last sss can match to its copy on the tape (the copy of the same
# coin nearest in time to when the bot saw its buy), three checks:
#   BUY:  our real price over its price (the bot's own "long fill ... vs its price" line in the journal) against the tape's copy,
#         which buys at the end of its slot;
#   SAME SALE TIME: the real SOL against the tape's value of the copy at the moment the bot really sold (the difference = real
#         fills and fees against the tape's);
#   EXIT: the unit's own rules (its config, the hybrid as hybrid-units gives it) replayed on the tape: which rule fires, when, and the
#         SOL, against the bot's real reason, second and SOL. If the replay sells elsewhere than the bot, every exit test on the tape
#         is off by that much.
# The hybrid's replay uses sss's walk-forward scores, not the live model's: a hybrid trade that differs may be the model only.
#   sudo /opt/rugsnipe/rvenv/bin/python -I land.py /var/lib/rugsnipe-screen/sss [/etc/rugsnipe] [unit]
import datetime as dt, glob, json, os, pickle, re, subprocess, sys, tomllib
import numpy as np

OUT = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"; ONLY = sys.argv[3] if len(sys.argv) > 3 else None
SINCE = float(os.environ.get("SINCE", 0)); BIG = 10 ** 9; HYB_SINCE = 1796118540   # the hybrid live, Dec 1 09:49 UTC
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
STAKE = S["stake"]
COP = {}
for c in S["copies"]:
    if c.get("mint") and not c.get("refused") and "pr" in c: COP.setdefault((c["wallet"], c["mint"]), []).append(c)
HAS_OD = any("od" in c for v in list(COP.values())[:3000] for c in v)
if not HAS_OD and not any("press" in (c.get("dec") or {}) for v in list(COP.values())[:3000] for c in v):
    sys.exit("these copies were saved before sss recorded sell pressure (Dec 2 20:46 UTC): a unit's sell pressure would be replayed "
             "as never firing. Run sss first, then this again.")
HYB = {}
try:
    for l in open(os.path.join(ETC, "hybrid-units")):
        f_ = l.split("#")[0].split()
        if f_: HYB[f_[0]] = (float(f_[1]) if len(f_) > 1 else 0.65, float(f_[2]) if len(f_) > 2 else 3.0)
except OSError: pass


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def live_exit(cf, solcoin):
    se = solcoin and cf.get("sol_exits", False); g = lambda k, d: cf.get(("sol_" + k) if se else k, cf.get(k, d))
    tp = float(g("take_profit", 99.0)); tp = None if tp >= 50 else tp
    tm = int(g("max_hold_s", 1790)); tm = None if tm >= 1790 else tm
    st = int(g("stall_s", 0)) or None
    sp = list(g("sell_pressure", []) or []); ps = (tuple(int(x) for x in sp) + (5, 60, 30)[len(sp):]) if sp else None
    tr = cf.get("trail") or None; tr = tuple(tr) if tr else None
    fo = "always" if cf.get("follow_its_sell") else ((cf["follow_early_s"][0], cf["follow_early_s"][1], float(cf.get("follow_early_below", 1.5)))
                                                       if cf.get("follow_early_s") else None)
    sl = float(g("stop", 0.0)) or None   # (Dec 4: the bot's stop, a multiple of the price its buy left)
    return tp, tr, tm, st, ps, fo, sl


def replay(c, hyb, L):
    """the unit's rules on the tape: (the rule that fires, the sale index)"""
    tp, tr, tm, st, ps, fo, sl = L
    pr, ar, slr, nr = c["pr"], c["ar"], c["slr"], c["nr"]; end = nr - 1; prem = float(c.get("prem") or 1.0); d_ = c.get("dec") or {}
    pk = np.maximum.accumulate(pr); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    R = {}
    if hyb:
        si = np.asarray(c.get("si", []), np.int64); sc = np.asarray(c.get("sc", []), float)
        if len(si) and len(sc) == len(si):
            pkf = pk[si] / prem; ka = first(pkf >= hyb[1]); kb = first(sc > hyb[0])
            if kb is not None and (ka is None or kb < ka): R["hybrid"] = int(si[kb])
    if tp is not None: R["tp"] = first(pr >= tp)
    if sl is not None: R["stop"] = first(pr <= sl)
    if tr is not None: R["trail"] = first((pk >= tr[0]) & (pr <= (1 - tr[1]) * pk))
    if tm is not None: R["time"] = first(ar >= tm)
    if st is not None: R["stall"] = first((pk >= prem) & (ar - lasthi >= st))
    if ps is not None:
        od = c.get("od")
        if od is not None and len(od) == nr:
            net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)]); lo = np.searchsorted(ar, ar - ps[1], side="left")
            R["sell_pressure"] = first((net[1:] - net[lo] >= ps[0]) & (ar >= ps[2]))
        else: R["sell_pressure"] = d_.get("press")
    fi = d_.get("its")
    if fi is not None and fo is not None and (fo == "always" or (fo[0] <= ar[fi] < fo[1] and pr[fi] < fo[2])): R["its_sell"] = fi
    R = {k: v for k, v in R.items() if v is not None}
    if not R: return "30 min", end
    k = min(R, key=R.get); return k, min(int(np.searchsorted(slr, slr[R[k]] + 1, "left")), end)


def fills(unit):
    """id -> our price over its price, from the bot's journal"""
    try: txt = subprocess.run(["journalctl", "-u", "rugsnipe-" + unit, "-o", "cat", "--no-pager", "-g", "long fill #"], capture_output=True,
                              text=True, timeout=600).stdout
    except Exception: return {}
    out = {}
    for m in re.finditer(r"long fill #(\d+) \S+ tokens \d+ paid .*?\(vs its price ([+-][\d.]+)%\)", txt): out[int(m.group(1))] = 1 + float(m.group(2)) / 100
    return out


units = []
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    if ONLY and n != ONLY: continue
    if cf.get("copy_wallet") and (ONLY or os.environ.get("ALL_UNITS") or subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0):
        units.append((n, cf))
print(f"LIVE AGAINST THE TAPE, each unit's real closed trades on the tape's days ({OUT}). BUY = our price over its price; SAME SALE TIME = "
      f"the SOL real against the tape at the moment the bot sold; EXIT = the unit's rules replayed on the tape against what the bot did.")
TOT = []
for n, cf in units:
    w = cf["copy_wallet"]; hyb = HYB.get(n); FX = fills(n); rows = []
    try: lines = open(os.path.join(cf.get("state_dir", f"/var/lib/rugsnipe-{n}"), "closed.jsonl")).read().splitlines()
    except OSError: lines = []
    nreal = 0
    for l in lines:
        try: p = json.loads(l)
        except Exception: continue
        if p.get("paper") or p.get("dropped") or not p.get("closed_ms"): continue
        if (p.get("seen_ms") or 0) / 1000 < SINCE: continue   # (SINCE: only trades made under the rules it runs now)
        nreal += 1
        cands = COP.get((w, p.get("mint")))
        if not cands: continue
        seen = (p.get("seen_ms") or 0) / 1000
        c = min(cands, key=lambda c: abs(c["t"] - seen))
        if abs(c["t"] - seen) > 60: continue
        st_ = (p.get("stake_lamports") or 0) / 1e9 or float(cf.get("stake_sol", 0.25)); net = (p.get("net_lamports") or 0) / 1e9
        te = (p.get("sell_sent_ms") or p["closed_ms"]) / 1000; ie = first(c["t"] + c["ar"] >= te); ie = c["nr"] - 1 if ie is None else ie
        # (the hybrid went live Dec 1 09:49 UTC: a trade before it is replayed without it, as the bot ran then)
        rule, ir = replay(c, hyb if seen >= HYB_SINCE else None, live_exit(cf, bool(c.get("solcoin"))))
        rows.append(dict(t=c["t"], mint=p["mint"], st=st_, net=net, reason=str(p.get("reason") or "?"), sec=te - c["t"],
                         tv=float(c["vr"][ie]) / STAKE * st_, rule=rule, rsec=float(c["ar"][ir]), rv=float(c["vr"][ir]) / STAKE * st_,
                         lp=FX.get(p.get("id")), tp_=float(c.get("prem") or float("nan")), lag=seen - c["t"]))
    print(f"\n   {n} ({w[:8]}, hybrid {'%g under %gx' % hyb if hyb else 'off'}): {nreal} real closed, {len(rows)} matched on the tape")
    if not rows: continue
    TOT.append((n, rows))
    lp = np.array([r["lp"] for r in rows if r["lp"]], float); tq = np.array([r["tp_"] for r in rows if r["lp"]], float); ta = np.array([r["tp_"] for r in rows], float)
    a = sum(r["net"] for r in rows); b = sum(r["tv"] for r in rows); cR = sum(r["rv"] for r in rows)
    same = sum(r["rule"] == r["reason"] or (r["rule"] == "time" and r["reason"] == "time") for r in rows)
    print(f"      BUY: our price over its price, median live {np.median(lp) if len(lp) else float('nan'):.3f}x, the tape {np.nanmedian(ta):.3f}x "
          f"({len(lp)} of {len(rows)} with a fill line in the journal); live dearer by 2%+ on {int(np.sum(lp > tq * 1.02))}, cheaper by 2%+ on {int(np.sum(lp < tq / 1.02))}; "
          f"we saw its buy {np.median([r['lag'] for r in rows]):+.2f} s after its block time (median)")
    print(f"      SAME SALE TIME: real {a:+.3f} SOL, the tape at the bot's sale moments {b:+.3f} SOL   (real - tape {a - b:+.3f}: our fills and fees)")
    print(f"      EXIT: its rules replayed on the tape {cR:+.3f} SOL against the bot's real {a:+.3f} (on the tape: replay {cR:+.3f} vs the bot's moments "
          f"{b:+.3f}, {cR - b:+.3f}); the same rule fired on {same} of {len(rows)}")
    pairs = {}
    for r in rows:
        k = (r["reason"], r["rule"]); q = pairs.setdefault(k, [0, 0.0, 0.0, [], 0.0]); q[0] += 1; q[1] += r["tv"]; q[2] += r["rv"]; q[3].append(r["rsec"] - r["sec"]); q[4] += r["net"]
    print(f"         {'bot sold on':14s} {'replay sells on':16s} {'trades':>6s} {'real':>8s} {'tape at bot':>11s} {'replay':>8s} {'replay later by (median s)':>27s}")
    for k, q in sorted(pairs.items(), key=lambda kv: -kv[1][0]):
        print(f"         {k[0]:14s} {k[1]:16s} {q[0]:6d} {q[4]:+8.3f} {q[1]:+11.3f} {q[2]:+8.3f} {np.median(q[3]):+27.0f}")
    print(f"         the 12 trades where the replay differs most (UTC; s after its buy; SOL):")
    print(f"         {'bought':11s} {'coin':8s} {'fill':>6s} {'tape':>6s} | {'bot':13s} {'at':>6s} {'real':>8s} {'tape':>8s} | {'replay':13s} {'at':>6s} {'SOL':>8s}")
    for r in sorted(rows, key=lambda r: -abs(r["rv"] - r["tv"]))[:12]:
        print(f"         {dt.datetime.fromtimestamp(r['t'], dt.timezone.utc):%m-%d %H:%M} {r['mint'][:8]} "
              f"{(r['lp'] or float('nan')):6.3f} {r['tp_']:6.3f} | {r['reason'][:13]:13s} {r['sec']:6.0f} {r['net']:+8.4f} {r['tv']:+8.4f} | "
              f"{r['rule'][:13]:13s} {r['rsec']:6.0f} {r['rv']:+8.4f}")
if len(TOT) > 1:
    print("\n   ALL UNITS   real SOL | tape at the bot's sale moments | its rules replayed")
    for n, rows in TOT:
        print(f"   {n:10s} {len(rows):4d} trades {sum(r['net'] for r in rows):+9.3f} | {sum(r['tv'] for r in rows):+9.3f} | {sum(r['rv'] for r in rows):+9.3f}")
