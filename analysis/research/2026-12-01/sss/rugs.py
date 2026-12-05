#!/usr/bin/env python3
# rugs.py (`sss rug`; Dec 5, the owner on a rug sniper's method, "this guy is legit ... be really smart ... we have the tape"). His edge:
# operators ("ruggers") mass-launch pump.fun coins and pump them with their own wallets; knowing a coin is theirs AT ITS CREATE, you buy in
# its first block and sell into their pump on a fixed take profit (+100-200%) or after ~150 s with no trade. He finds them by (1) the dev
# wallet's funding (a fresh wallet funded from an exchange with the operator's usual amounts, creating right after), (2) "reference
# wallets", the operator's pump wallets that buy each of his coins in the first candle at nearly the same market cap, 20-30 buys a week
# with a poor win rate, and (3) copying those wallets. His fingerprints: the dev buy's size, the bundle (other buys in the create's slot),
# the first candle's height.
# This reads the tape ONCE (every create and the first 30 minutes of each SOL-priced coin's trades) and saves, per coin: the creator, the
# dev buy, the create slot's other buys (the bundle), the price path's outcome for a 0.25 SOL buy at the END OF THE CREATE SLOT (E0, block 0,
# his entry) and at the end of the NEXT slot (E1, ours when the buy lands a slot late) under a few fixed exits, and its first 15 s of
# buyers (the reference-wallet candidates). rugrank.py does the analysis on the saved coins: clusters (operators), rolling tests.
#   sudo /opt/rugsnipe/rvenv/bin/python -I rugs.py /var/lib/rugsnipe-tape OUT_DIR
import collections, glob, gzip, json, os, pickle, sys, time
import numpy as np

TAPE, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
WIN, EARLY, ST, FEES = 1800.0, 15.0, 0.25, 0.013
# exits: (name, take profit as a multiple of our stake's value or None, no-activity seconds or None, max hold seconds)
EXITS = [("tp1.5/na150", 1.5, 150, WIN), ("tp2/na150", 2.0, 150, WIN), ("tp3/na150", 3.0, 150, WIN), ("tp2/na60", 2.0, 60, WIN),
         ("tp2/600s", 2.0, None, 600), ("none/na150", None, 150, WIN),
         # (Dec 5, the last test of his method: the coins that pump are the bundled ones, and the bundle dumps under a block-0 entry; does
         # selling BEFORE the dump pay? lower take profits and short timers, the sale at the state seen at the timer)
         ("tp1.2/na150", 1.2, 150, WIN), ("tp1.3/na150", 1.3, 150, WIN), ("tp1.3/30s", 1.3, None, 30), ("tp1.5/30s", 1.5, None, 30),
         ("tp2/60s", 2.0, None, 60), ("t5s", None, None, 5), ("t10s", None, None, 10), ("t20s", None, None, 20), ("t30s", None, None, 30),
         ("t60s", None, None, 60)]
T0 = time.time()
def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", file=sys.stderr, flush=True)
files = sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))
UID = {}; NB = collections.Counter(); AGENT = "BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s"   # wallet -> int; wallet -> its buys on the whole tape (SOL coins)
def uid(u):
    global AGENT_ID
    i = UID.get(u)
    if i is None:
        i = UID[u] = len(UID)
        if u == AGENT: AGENT_ID = i
    return i


AGENT_ID = None
def outcome(R, s0, t0, creator_id):
    """R: rows (slot, ts, is_buy, uid, sol, vtok, vsol, sig_is_create). The coin's record, or None."""
    slot = np.array([r[0] for r in R], np.int64); ts = np.array([r[1] for r in R]); vt = np.array([r[5] for r in R], float); vq = np.array([r[6] for r in R], float)
    buy = np.array([r[2] for r in R], bool); us = np.array([r[3] for r in R], np.int64); sol = np.array([r[4] for r in R], float)
    ok = (vt > 0) & (vq > 0)
    if ok.sum() < 2: return None
    slot, ts, vt, vq, buy, us, sol = slot[ok], ts[ok], vt[ok], vq[ok], buy[ok], us[ok], sol[ok]
    K = vt * vq; px = vq / vt; n = len(px)
    # (Dec 5, sss rug fund why: 1,482 of 6,565 "dev wallets" had no transaction at all on chain. The create event names a `creator` (the
    # creator-fee address, any key the launcher sets) and a `user` (the wallet that signed and paid): the dev is the user, its buy is
    # the buy inside the create transaction. Before, a coin whose creator-fee address was another key had a dev buy of 0 and its dev's
    # buy counted as a bundle buy.)
    cx = np.array([r[7] for r in R], bool)[ok]
    dev = [i for i, r in enumerate(R) if r[7] and r[2]]
    dev_sol = float(sum(R[i][4] for i in dev)) / 1e9
    b0 = (slot == s0) & buy & (us != creator_id) & ~cx
    # (Dec 5: Mayhem-mode coins, CreateV2 with its flag set, pump.fun's agent trading them: their reserves move with no trade on the tape
    # and the virtual SOL falls under the 30 SOL every regular curve starts at; no floor. A regular curve never goes under 30 SOL.)
    rec = dict(dev_sol=dev_sol, b0_n=int(b0.sum()), b0_users=len(set(us[b0].tolist())), b0_sol=float(sol[b0].sum()) / 1e9, ntr=n,
               px_dev=float(px[0]), mayhem=bool(vq.min() < 29.5e9))
    # (Dec 5, sss rug sample: that test looks at the price's future, it keeps the Mayhem coins the agent pushed UP. Direction-free: pump.fun's
    # agent (BwWK17cb) trading the coin at any time, or reserves that move with no trade (each row's change against its own SOL, 0.02 SOL
    # and 3% of the trade allowed for fees and the tape's order within a slot).)
    exp = np.where(buy, sol, -sol)[1:]; dv = np.diff(vq)
    rec["jumps"] = int(np.sum(np.abs(dv - exp) > 0.02e9 + 0.03 * np.abs(exp)))
    rec["agent"] = bool(AGENT_ID is not None and np.any(us == AGENT_ID))
    rec["mayhem"] = rec["agent"] or rec["jumps"] > 0
    for lab, last_slot in (("E0", s0), ("E1", s0 + 1)):
        je = int(np.searchsorted(slot, last_slot, "right")) - 1
        if je < 0 or je >= n - 1: rec[lab] = None; continue
        f = 0.0125; q = ST * 1e9 / (1 + f); v0 = vt[je]; H = v0 - K[je] / (K[je] / v0 + q)
        s = slice(je, None); vts = vt[s]; Ks = K[s]; t = ts[s] - ts[je]; sl = slot[s]
        v = np.where(vts > H, Ks / (vts - H) - Ks / vts, 0.0) * (1 - f) / (q * (1 + f)) - 1 - FEES
        vend = v[np.searchsorted(sl, sl, "right") - 1]          # a decision on row i sells at the end of row i's slot
        gap = np.concatenate([t[1:] - t[:-1], [1e9]])           # seconds to the next trade (none: the coin went quiet)
        res = {}
        for name, tp, na, hold in EXITS:
            k = None
            if tp is not None:
                hit = np.flatnonzero((np.arange(len(v)) >= 1) & (v >= tp - 1) & (t <= hold))
                if len(hit): k = ("tp", int(hit[0]))
            if na is not None:
                q_ = np.flatnonzero((gap >= na) & (t + na <= hold))
                if len(q_) and (k is None or q_[0] < k[1]): k = ("na", int(q_[0]))
            if k is None:
                j = int(np.searchsorted(t, hold, "right")) - 1; k = ("time", max(j, 0))
            res[name] = (float(vend[k[1]]), k[0], float(t[k[1]]))
        rec[lab] = dict(mult=float(px[je] / px[0]), ath=float(px[je:].max() / px[je]), low=float(px[je:].min() / px[je]), t_ath=float(t[int(np.argmax(px[je:]))]), res=res)
    eb = {}
    for i in range(n):
        if ts[i] - t0 > EARLY: break
        if buy[i] and us[i] != creator_id and not cx[i] and int(us[i]) not in eb:
            eb[int(us[i])] = (int(slot[i] - s0), round(float(ts[i] - t0), 2), float(px[i] / px[0]), float(sol[i]) / 1e9)
    rec["early"] = eb
    return rec


ACT = {}; COINS = []; n = 0; ncre = 0; skipped = collections.Counter()
def finish(m):
    a = ACT.pop(m)
    r = outcome(a["R"], a["slot"], a["ts"], a["cid"]) if a["R"] else None
    if r is None: skipped["no path"] += 1; return
    r.update(mint=m, creator=a["creator"], dev=a["dev"], cid=a["cid"], slot=a["slot"], ts=a["ts"], symbol=a["sym"]); COINS.append(r)
for f in files:
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                n += 1
                if n % 10_000_000 == 0: prog(f"{n:,} lines, {ncre:,} creates, {len(COINS):,} coins done, {len(ACT):,} open")
                try: r = json.loads(l)
                except Exception: continue
                k = r.get("k"); m = r.get("mint"); t = float(r.get("ts") or 0)
                if n % 200_000 == 0 and t:   # close the coins whose 30 minutes are over
                    for mm in [mm for mm, aa in ACT.items() if t - aa["ts"] > WIN + 5]: finish(mm)
                if k == "c":
                    q = r.get("quote_mint")
                    if q and q not in (SOLQ, WSOL): skipped["token-priced"] += 1; continue
                    ncre += 1; cr = r.get("creator") or r.get("user") or ""; dv = r.get("user") or cr   # dv = the signer (the dev), cr = the creator-fee address
                    ACT[m] = dict(slot=int(r.get("slot") or 0), ts=t, sig=r.get("sig"), creator=cr, dev=dv, cid=uid(dv), sym=r.get("symbol"), R=[])
                    continue
                if k != "t": continue
                u = r.get("user") or ""
                if r.get("is_buy") and not (r.get("quote_mint") and r.get("quote_mint") not in (SOLQ, WSOL)): NB[uid(u)] += 1
                a = ACT.get(m)
                if a is None: continue
                if t - a["ts"] > WIN: finish(m); continue
                a["R"].append((int(r.get("slot") or 0), t, bool(r.get("is_buy")), uid(u), float(r.get("sol") or 0), float(r.get("vtok") or 0),
                               float(r.get("vsol") or 0), r.get("sig") == a["sig"]))
    except (EOFError, OSError): continue
for mm in list(ACT): finish(mm)
prog(f"done: {n:,} lines, {ncre:,} SOL-priced creates, {len(COINS):,} coins kept ({dict(skipped)})")
inv = {i: u for u, i in UID.items()}
need = {u for c in COINS for u in c["early"]} | {c["cid"] for c in COINS}
with open(os.path.join(OUT, "coins.pkl"), "wb") as fh:
    pickle.dump(dict(coins=COINS, wallet={i: inv[i] for i in need}, nbuys={i: NB[i] for i in need}, exits=[e[0] for e in EXITS]), fh)

# ---- the baseline: every SOL coin sniped blindly (it should lose: the edge, if any, is in WHICH coins)
print(f"RUG SNIPING ON THE TAPE: {len(COINS):,} SOL-priced pump.fun coins created ({len(files)} tape files), 0.25 SOL a copy, 1.3% fees. "
      f"E0 = bought at the end of the create's slot (block 0, his entry), E1 = at the end of the next slot (a slot late).")
print(f"   Mayhem-mode coins (no floor; pump.fun's agent trading them, or reserves moving with no trade): {sum(c['mayhem'] for c in COINS):,} of {len(COINS):,} "
      f"(the agent on {sum(c['agent'] for c in COINS):,}); "
      f"below, the REGULAR coins only.")
for lab in ("E0", "E1"):
    X = [c[lab] for c in COINS if c.get(lab) and not c["mayhem"]]
    print(f"\n   {lab}: {len(X):,} coins with a trade after it; entry over the dev's price median {np.median([x['mult'] for x in X]):.2f}x; "
          f"reached 2x after the entry {np.mean([x['ath'] >= 2 for x in X]) * 100:.1f}%, 3x {np.mean([x['ath'] >= 3 for x in X]) * 100:.1f}%")
    for name in (e[0] for e in EXITS):
        v = np.array([x["res"][name][0] for x in X])
        print(f"      every coin, {name:12s}: mean {v.mean() * 100:+6.1f}% a copy, won {np.mean(v > 0) * 100:4.1f}%")
print("\n   READ IT: blind sniping of every coin loses; the question is whether the coins of SOME creators / operators (rugrank.py) win, "
      "and whether that is known at the create.")
