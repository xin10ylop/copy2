#!/usr/bin/env python3
# rugfund.py (`sss rug fund`; Dec 5, the owner on the rug sniper's method: "do that here, the edge exists we just need to find it"): his
# FUNDING TRACKING, the part the tape cannot see. An operator mass-launches coins from fresh dev wallets, each funded from his own wallets
# just before the create; he follows the money to find the operators, keeps the ones whose coins pump, and snipes their next creates.
# Here: every regular coin's dev wallet (rugs.py's coins.pkl, a dev of at most DEVMAX coins on the tape: his "dev per created" filter;
# a reused dev wallet is its own operator, sss rug rank section 4) traced to the wallet that sent it its SOL (Helius: the dev's oldest
# successful transaction, the account that lost the most SOL in it), and that funder's own funder (HOP 2: an operator's funding wallet is
# often itself fresh, fed from his main wallet). Known BEFORE the create, so a coin's operator is known when we would snipe it: no
# look-ahead. Then the same rolling test as rugrank.py (each day the funders with MINC+ coins before it, ranked on those coins only, the
# top N traded on every coin they fund that day; against N at random), at E0 (block 0) and E1 (a slot late), the fixed exit and each
# operator's own exit picked on the days before; and what else funding shows at the create (a dev funded seconds before it, the amount).
#   python3 -I rugfund.py fetch OUT_DIR      (Helius; the key from OUT_DIR/.helius_url, never printed; cached in OUT_DIR/fund.jsonl, resumes;
#                                             creators in random order, so a part-done cache already covers every day)
#   python3 -I rugfund.py rank OUT_DIR [EXIT]  (on what is cached; seconds)
# Credits: getSignaturesForAddress + getTransaction, 1 credit each (Helius billing page, Dec 5): about 2 a wallet.
import collections, concurrent.futures as cf, datetime as dt, json, os, pickle, random, sys, threading, time, urllib.error, urllib.request
import numpy as np

MODE, OUT = sys.argv[1], sys.argv[2]; EX = sys.argv[3] if len(sys.argv) > 3 else "tp2/na150"
D = pickle.load(open(os.path.join(OUT, "coins.pkl"), "rb"))
AGENT = "BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s"
_aid = {u for u, w in D["wallet"].items() if w == AGENT}
def is_mayhem(c): return bool(c.get("mayhem")) or any(u in _aid for u in c["early"])
C = [c for c in D["coins"] if not is_mayhem(c) and (c.get("E0") or c.get("E1"))]
DEVMAX = int(os.environ.get("DEVMAX", 10)); MINC = int(os.environ.get("MINC", 5)); ST = 0.25
MINP = int(os.environ.get("MINP", 10)); MINH = int(os.environ.get("MINH", 8))
# (Dec 5, sss rug fund why: the dev is the wallet that SIGNED the create (rugs.py's `dev`); the create's `creator` is the creator-fee
# address, any key the launcher sets (1,482 of the first 6,565 had never made a transaction). coins.pkl from before that fix has no
# `dev`: its creator is used, as then.)
DV = lambda c: c.get("dev") or c["creator"]
NDEV = collections.Counter(DV(c) for c in C)
C = [c for c in C if NDEV[DV(c)] <= DEVMAX]
FJ = os.path.join(OUT, "fund.jsonl")
SYS = "11111111111111111111111111111111"


def load():
    F = {}
    if os.path.exists(FJ):
        for ln in open(FJ):
            try: r = json.loads(ln); F[r["w"]] = r
            except ValueError: pass
    return F


if MODE == "fetch":
    URL = open(os.path.join(OUT, ".helius_url")).read().strip()
    AT = int(os.environ.get("AT_ONCE", 16)); MAXPG = int(os.environ.get("MAXPG", 1)); RPS = float(os.environ.get("RPS", 9))
    lock = threading.Lock(); F = load(); out = open(FJ, "a"); stats = collections.Counter(); t0 = time.time()
    # (Dec 5, the first run: 8 then 24 calls at once stalled after the first 500 wallets: Helius refused calls over the plan's rate
    # (429) and each thread slept up to 30 s per refusal. Now the calls are spaced to RPS a second across the threads, a refusal
    # waits a second and slows the pace a little (x1.1; x1.3 with a slow recovery left it at 3.5 calls a s on a 9-a-s plan), and the
    # progress line counts the refusals.)
    pace = {"next": time.time(), "gap": 1.0 / RPS}

    def rpc(m, p):
        for a in range(40):
            with lock:
                now = time.time(); wait = pace["next"] - now; pace["next"] = max(now, pace["next"]) + pace["gap"]
            if wait > 0: time.sleep(wait)
            try:
                with urllib.request.urlopen(urllib.request.Request(URL, json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode(),
                                                                    {"Content-Type": "application/json"}), timeout=60) as r: j = json.load(r)
                if "result" in j:
                    with lock: pace["gap"] = max(1.0 / RPS, pace["gap"] * 0.98)
                    return j["result"]
                if (j.get("error") or {}).get("code") not in (429, -32429, -32005, -32603): raise RuntimeError(f"helius {m}: {str(j.get('error'))[:200]}")
                code = 429
            except urllib.error.HTTPError as ex:
                if ex.code == 401 or ex.code == 403: raise RuntimeError(f"helius HTTP {ex.code}: the key is refused (out of credits?)")
                if ex.code not in (429, 500, 502, 503, 504): raise RuntimeError(f"helius HTTP {ex.code}")
                code = ex.code
            except (OSError, ValueError): code = "net"
            with lock:
                stats[f"refused {code}"] += 1
                if code == 429: pace["gap"] = min(pace["gap"] * 1.1, 2.0)
            time.sleep(1 + random.random())
        raise RuntimeError(f"helius {m}: no answer after 40 tries")

    def first_funding(w):
        """the wallet's oldest successful transaction: who sent it SOL there (the account that lost the most), how much, when"""
        before = None; oldest = None; n = 0
        for _ in range(MAXPG):
            p = {"limit": 1000}
            if before: p["before"] = before
            s = rpc("getSignaturesForAddress", [w, p]); n += len(s)
            ok = [x for x in s if x.get("err") is None]
            if ok: oldest = ok[-1]
            if len(s) < 1000: break
            before = s[-1]["signature"]
        else:
            return dict(w=w, n=n, busy=1)   # more than MAXPG x 1,000 transactions: its first is out of reach (a bot, not a fresh dev)
        if not oldest: return dict(w=w, n=n, why="no successful transaction")
        t = rpc("getTransaction", [oldest["signature"], {"encoding": "json", "maxSupportedTransactionVersion": 1}])
        if not t: return dict(w=w, n=n, why="transaction not found")
        m = t["transaction"]["message"]; la = t["meta"].get("loadedAddresses") or {}
        keys = m["accountKeys"] + la.get("writable", []) + la.get("readonly", [])
        pre, post = t["meta"]["preBalances"], t["meta"]["postBalances"]
        if w not in keys: return dict(w=w, n=n, why="not in its first transaction's keys")
        i = keys.index(w); gain = (post[i] - pre[i]) / 1e9
        dl = [((post[j] - pre[j]) / 1e9, keys[j]) for j in range(len(pre)) if j != i]
        lost, src = min(dl) if dl else (0, None)
        return dict(w=w, n=n, ts=t.get("blockTime") or oldest.get("blockTime"), gain=round(gain, 6), src=src if lost < -0.001 else None,
                    lost=round(-lost, 6), payer=keys[0], pre=pre[i], sig=oldest["signature"])

    def run(ws, label):
        todo = [w for w in ws if w not in F]
        print(f"{label}: {len(ws):,} wallets, {len(todo):,} to fetch (about {2 * len(todo):,} credits)", file=sys.stderr, flush=True)
        with cf.ThreadPoolExecutor(AT) as ex:
            futs = {ex.submit(first_funding, w): w for w in todo}
            for k, f in enumerate(cf.as_completed(futs), 1):
                r = f.result()
                with lock:
                    F[r["w"]] = r; out.write(json.dumps(r) + "\n")
                    stats["src" if r.get("src") else "busy" if r.get("busy") else "none"] += 1
                if k % 100 == 0 or k == len(todo):
                    out.flush(); el = time.time() - t0
                    print(f"{label}: {k:,} of {len(todo):,} ({k / el:.1f} a s, {1 / pace['gap']:.1f} calls a s, about {(len(todo) - k) / max(k / el, 0.01) / 60:.0f} min left) "
                          f"{dict(stats)}", file=sys.stderr, flush=True)

    # the devs of coins with buyers in the create slot (the operators' pumped coins: 13-26% reach 2x, sss rug diag) first, then the
    # rest (an empty create slot: 1-8% reach 2x); random within each, so a part-done cache still covers every day
    devs = sorted({DV(c) for c in C}); random.seed(5); random.shuffle(devs)
    pri = {DV(c) for c in C if c["b0_n"] >= 1}
    devs = [w for w in devs if w in pri] + [w for w in devs if w not in pri]
    print(f"   {len(pri):,} of {len(devs):,} dev wallets made a coin with buyers in its create slot: those first", file=sys.stderr, flush=True)
    run(devs, "1. the dev wallets")
    # 2. the funders' funders: a funder that funded few devs is likely a fresh hop of the operator's; a busy one (an exchange, a hub) is not
    nf = collections.Counter(F[w]["src"] for w in devs if F.get(w, {}).get("src"))
    hop = sorted(s for s, n in nf.items() if n <= int(os.environ.get("HOPMAX", 3)) and s not in F); random.shuffle(hop)
    run(hop, "2. their funders' funders")
    out.close(); sys.exit(0)

# ----------------------------------------------------------------- rank
F = load()
day = lambda t: int(t // 86400); utc = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
for c in C: c["day"] = day(c["ts"])
CALL = list(C)
C = [c for c in C if F.get(DV(c), {}).get("src")]
DAYS = sorted({c["day"] for c in C})
NF = collections.Counter(F[w]["src"] for w in {DV(c) for c in C})
HUB = int(os.environ.get("HUB", 1000000))


def root(c):
    """hop 1 = the dev's funder; hop 2 = that funder's funder when hop 1 funded only HOPMAX devs or fewer (a fresh hop) and is known"""
    s = F[DV(c)]["src"]
    if NF[s] <= int(os.environ.get("HOPMAX", 3)) and F.get(s, {}).get("src"): return F[s]["src"]
    return s


EXN = list(D.get("exits") or sorted(C[0]["E1"]["res"]))
# (Dec 5: rugexit.py's exits that follow the insiders' sale, merged into each coin's exits when OUT/ins.pkl is there)
if os.path.exists(os.path.join(OUT, "ins.pkl")):
    _I = pickle.load(open(os.path.join(OUT, "ins.pkl"), "rb"))
    for c in CALL:
        for lab in ("E0", "E1"):
            r = _I["res"].get(c["mint"], {}).get(lab)
            if c.get(lab) and r: c[lab]["res"].update(r)
    CALL = [c for c in CALL if all(not c.get(lab) or len(c[lab]["res"]) > len(EXN) for lab in ("E0", "E1"))]
    C = [c for c in C if all(not c.get(lab) or len(c[lab]["res"]) > len(EXN) for lab in ("E0", "E1"))]
    EXN += _I["exits"]; del _I
val = lambda c, lab, ex=EX: c[lab]["res"][ex][0] if c.get(lab) else None
nf2 = collections.Counter(root(c) for c in C)
print(f"FUNDING TRACKING (rugs.py's regular coins, dev wallets of at most {DEVMAX} coins, Mayhem coins out): {len(C):,} coins whose dev's funder is known "
      f"({len({DV(c) for c in C}):,} dev wallets), {utc(DAYS[0])} to {utc(DAYS[-1])}; exit {EX}, 0.25 SOL a copy.")
print(f"   funders (hop 1): {len(NF):,}; funding 2+ devs {sum(1 for n in NF.values() if n >= 2):,}, 10+ {sum(1 for n in NF.values() if n >= 10):,}. "
      f"Roots (hop 2 through a fresh funder): {len(nf2):,}.")
fr = np.array([c["ts"] - F[DV(c)]["ts"] for c in C if F[DV(c)].get("ts")])
print(f"   time from the dev's first funding to the create: median {np.median(fr):.0f} s; under 60 s {np.mean(fr < 60) * 100:.0f}%, under 10 min "
      f"{np.mean(fr < 600) * 100:.0f}%, over a day {np.mean(fr > 86400) * 100:.0f}%")


def stat(cs, lab, ex=EX):
    v = [val(c, lab, ex) for c in cs if c.get(lab)]
    return (np.mean(v) if v else float("nan"), len(v), sum(v) * ST)


for name, kf, CS in (("hop 1 (the dev's funder)", lambda c: F[DV(c)]["src"], C), ("root (hop 2 through a fresh funder)", root, C),
                     ("the creator-fee address, where it is not the dev (known at the create, no funding needed)",
                      lambda c: c["creator"] if c.get("dev") and c["creator"] != c["dev"] else None, CALL)):
    G = collections.defaultdict(list)
    for c in CS:
        k = kf(c)
        if k: G[k].append(c)
    print(f"\n   THE BIGGEST FUNDERS, {name}: coins, days, devs | dev buy SOL, bundle | E0 % a copy, SOL | E1 % a copy, SOL | 2x+ after E1")
    for k, cs in sorted(G.items(), key=lambda kv: -len(kv[1]))[:15]:
        e0 = stat(cs, "E0"); e1 = stat(cs, "E1")
        print(f"      {k[:8]} {len(cs):6,} {len({c['day'] for c in cs}):3d} {len({DV(c) for c in cs}):6,} | {np.median([c['dev_sol'] for c in cs]):6.2f} "
              f"{np.median([c['b0_n'] for c in cs]):3.0f} | {e0[0] * 100:+6.1f}% {e0[2]:+8.2f} | {e1[0] * 100:+6.1f}% {e1[2]:+8.2f} | "
              f"{np.mean([c['E1']['ath'] >= 2 for c in cs if c.get('E1')]) * 100:3.0f}%")
    tot = {lab: stat([c for cs in G.values() if len(cs) >= MINC for c in cs], lab) for lab in ("E0", "E1")}
    print(f"      every funder of {MINC}+ coins: E0 {tot['E0'][0] * 100:+.1f}% a copy on {tot['E0'][1]:,}, E1 {tot['E1'][0] * 100:+.1f}%")

    print(f"\n   THE ROLLING TEST, {name}: each day the funders with {MINC}+ coins before it (at most HUB={HUB} in all), ranked on those coins "
          f"only, the top N trade every coin they fund that day (SOL at 0.25 a copy, by day). Ranked by their mean (fixed exit, or each one's own "
          f"exit), or (Dec 5, the owner: \"knowing who to follow\") by how RELIABLY their coins pump: the share of their coins that reached 2x after "
          f"the entry, with {MINP}+ coins before:")
    random.seed(7)
    MODES = ("fixed " + EX, "its own exit", "pump rate, " + EX, "pump rate, own exit"); NS = (5, 10, 20, 50, "random 20")
    for lab in ("E0", "E1"):
        # each group's results by day, once (each coin's exits and its peak after the entry); then each test day's past and that day
        BY = {k: collections.defaultdict(list) for k, cs in G.items() if len(cs) <= HUB}
        for k in BY:
            for c in G[k]:
                if c.get(lab): BY[k][c["day"]].append((c[lab]["res"], c[lab]["ath"]))
        R = {(m, N): [0.0, 0, 0, 0, []] for m in MODES for N in NS}
        for d in DAYS[3:]:
            past = {k: [r for dd, rs in v.items() if dd < d for r in rs] for k, v in BY.items()}
            for m in MODES:
                pr = m.startswith("pump")
                elig = [k for k, v in past.items() if len(v) >= (MINP if pr else MINC)]
                own = not m.endswith(EX)
                best = {k: (max(EXN, key=lambda e: np.mean([r[0][e][0] for r in past[k]])) if own else EX) for k in elig}
                score = {k: (np.mean([r[1] >= 2 for r in past[k]]) + 1e-6 * np.mean([r[0][best[k]][0] for r in past[k]]) if pr
                             else np.mean([r[0][best[k]][0] for r in past[k]])) for k in elig}
                rank = sorted(elig, key=lambda k: -score[k])
                for N in NS:
                    pick = random.sample(elig, min(20, len(elig))) if N == "random 20" else rank[:N]
                    s_ = sum(r[0][best[k]][0] for k in pick for r in BY[k].get(d, [])) * ST; n_ = sum(len(BY[k].get(d, [])) for k in pick)
                    a = R[(m, N)]; a[0] += s_; a[1] += s_ > 0; a[2] += 1; a[3] += n_; a[4].append(s_)
        for m in MODES:
            for N in NS:
                tot, up, nd, ncp, per = R[(m, N)]
                print(f"      {lab} {m:22s} top {str(N):9s}: {tot:+8.2f} SOL on {ncp:5d} copies, {up} of {nd} days up; by day " + " ".join(f"{x:+.2f}" for x in per))

    # Does an operator STAY good? (the owner: "track him") The days split in half: the funders with MINH+ coins in each half; picked on
    # half 1 (by mean at E1, or by pump rate), what their coins did in half 2; and who they are.
    mid = DAYS[len(DAYS) // 2]
    H = {}
    for k, cs in G.items():
        h1 = [c for c in cs if c.get("E1") and c["day"] < mid]; h2 = [c for c in cs if c.get("E1") and c["day"] >= mid]
        if len(h1) >= MINH and len(h2) >= MINH:
            f = lambda xs: (np.mean([c["E1"]["res"][EX][0] for c in xs]), np.mean([c["E1"]["ath"] >= 2 for c in xs]), len(xs))
            H[k] = (f(h1), f(h2))
    print(f"\n   DOES AN OPERATOR STAY GOOD? {name}: {len(H):,} funders with {MINH}+ coins in each half (split {utc(mid)}), E1, {EX}:")
    if len(H) >= 10:
        a = np.array([[v[0][0], v[1][0], v[0][1], v[1][1]] for v in H.values()])
        rk = lambda x: np.argsort(np.argsort(x))
        print(f"      rank correlation, half 1 against half 2: mean {np.corrcoef(rk(a[:, 0]), rk(a[:, 1]))[0, 1]:+.2f}, "
              f"pump rate {np.corrcoef(rk(a[:, 2]), rk(a[:, 3]))[0, 1]:+.2f}   (0 = no memory; an operator worth tracking needs clearly above 0)")
        print(f"      all of them in half 2: {np.mean(a[:, 1]) * 100:+.1f}% a copy, pump rate {np.mean(a[:, 3]) * 100:.0f}%")
        for lab_, col in (("mean", 0), ("pump rate", 2)):
            top = sorted(H, key=lambda k: -H[k][0][col])[:10]
            n2 = sum(H[k][1][2] for k in top); m2 = sum(H[k][1][0] * H[k][1][2] for k in top) / n2
            print(f"      the top 10 by half-1 {lab_}: half 2 {m2 * 100:+.1f}% a copy on {n2} coins ({m2 * n2 * ST:+.2f} SOL), "
                  f"{sum(H[k][1][0] > 0 for k in top)} of 10 up")
            for k in top:
                (m1, p1, n1), (m2_, p2, n2_) = H[k]
                print(f"         {k}  half 1 {m1 * 100:+6.1f}% pump {p1 * 100:3.0f}% on {n1:4d} | half 2 {m2_ * 100:+6.1f}% pump {p2 * 100:3.0f}% on {n2_:4d}")

# what else funding shows at the create, on every coin (no ranking): how fresh the dev is, how much it got
print(f"\n   KNOWN AT THE CREATE FROM FUNDING, every coin (E0 | E1 % a copy, {EX}; 2x+ after E1):")
def band(lab, cs):
    e0 = stat(cs, "E0"); e1 = stat(cs, "E1")
    print(f"      {lab:42s} {e0[1]:7,} coins  {e0[0] * 100:+6.1f}% | {e1[0] * 100:+6.1f}%   {np.mean([c['E1']['ath'] >= 2 for c in cs if c.get('E1')]) * 100 if cs else float('nan'):3.0f}%")
for lo, hi, lab in ((0, 60, "dev funded under 60 s before the create"), (60, 600, "60 s - 10 min"), (600, 3600, "10 min - 1 h"),
                    (3600, 86400, "1 h - 1 day"), (86400, 1e12, "over a day")):
    band(lab, [c for c in C if F[DV(c)].get("ts") and lo <= c["ts"] - F[DV(c)]["ts"] < hi])
for lo, hi in ((0, 0.1), (0.1, 0.5), (0.5, 1), (1, 2), (2, 5), (5, 1e9)):
    band(f"dev funded {lo:g}-{hi if hi < 1e8 else 'up':} SOL", [c for c in C if lo <= F[DV(c)].get("gain", 0) < hi])
band(f"its funder funded 1 dev", [c for c in C if NF[F[DV(c)]['src']] == 1])
band(f"its funder funded 2-9 devs", [c for c in C if 2 <= NF[F[DV(c)]['src']] <= 9])
band(f"its funder funded 10-99 devs", [c for c in C if 10 <= NF[F[DV(c)]['src']] <= 99])
band(f"its funder funded 100+ devs (an exchange?)", [c for c in C if NF[F[DV(c)]['src']] >= 100])
print("\n   READ IT: the rolling test is his method on chain data known before each create. If the top funders of the days before make money "
      "the next day at E1 (where the bot lands), in most days and on hundreds of copies, it is worth building into the bot; if only at E0, "
      "it needs block-0 landing; if not even there, funding does not pick his operators' winners on this tape.")
