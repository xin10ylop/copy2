#!/usr/bin/env python3
# qqqexport.py (`sss qqq export`; Dec 5, the owner: "analyze every single QQQ trade. If you need them from the box, I can give them to
# you ... then you fix the tape. When the tape produces exactly what the live trades on QQQ produce, then we are ready to search").
# One file with everything the trade-by-trade study needs, nothing secret in it (no key, no RPC URL: the journal's URLs are blanked,
# the config's credential and path keys left out):
#   qqq/closed*.jsonl, positions.json   qqq's own book: every real and paper trade as the bot recorded it (signatures, slots, amounts)
#   journal.txt.gz                      the unit's journal ("long ..." lines: seen, skip, fill, sell, failed), unix times
#   config.json                         the unit's settings as they are now (the history is in CLAUDE.md)
#   prices.json                         the last sss's quote-token prices (a float's value in SOL)
#   tape_coins.jsonl.gz                 one line per coin: mint, quote token, kind, the window kept
#   tape_trades.csv.gz                  the RAW tape for every coin qqq traded and every TOKEN coin wallet 4 bought, from 300 s before
#                                       wallet 4's first trade to 2400 s after its last (at most 8000 trades a coin):
#                                       coin#,n,slot,ts,buy,user,quote_amount,tok,vtok,vquote,fee_bps,fee,creator_fee,sig
#                                       (user: W = wallet 4, B = our bot wallet, else its first 6 letters; sig only on W and B rows)
#   w4_sol.csv.gz                       wallet 4's OWN trades on its SOL-priced coins (what it does there; no other trader's rows)
#   reports/                            the last sss qqq / land / exec reports, if any
# Two passes over the tape (who traded what, then the rows), about 20-30 minutes; then one file to hand over.
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqexport.py /var/lib/rugsnipe-tape OUT_DIR [/etc/rugsnipe] [/var/lib/rugsnipe-long]
import collections, glob, gzip, json, os, re, shutil, subprocess, sys, time, tomllib

TAPE, OUT = sys.argv[1], sys.argv[2]; ETC = sys.argv[3] if len(sys.argv) > 3 else "/etc/rugsnipe"
SD = sys.argv[4] if len(sys.argv) > 4 else "/var/lib/rugsnipe-long"
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; OURW = "Eao8T2Pk2aDzPWUFCA8si7oWd5ndFKfnX3HjYMpERst6"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
PRE, POST, MAXR = 300, 2400, 8000; T0 = time.time()


def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", flush=True)


os.makedirs(os.path.join(OUT, "qqq"), exist_ok=True); os.makedirs(os.path.join(OUT, "reports"), exist_ok=True)
# ---- qqq's book
MINE = set()
for f in sorted(glob.glob(os.path.join(SD, "closed*.jsonl"))) + [os.path.join(SD, "positions.json")]:
    if not os.path.exists(f): continue
    shutil.copy(f, os.path.join(OUT, "qqq", os.path.basename(f)))
    for l in open(f):
        for m in re.findall(r'"mint":\s*"([1-9A-HJ-NP-Za-km-z]{32,44})"', l): MINE.add(m)
prog(f"qqq's book: {len(MINE):,} coins")
# ---- the journal (URLs and anything like a key blanked)
try:
    p = subprocess.run(["journalctl", "-u", "rugsnipe-long", "-o", "short-unix", "--no-pager", "-g", "long "], capture_output=True, text=True, timeout=900)
    red = re.compile(r"(https?|wss?)://\S+|(api[-_]?key|token|secret)=\S+", re.I)
    with gzip.open(os.path.join(OUT, "journal.txt.gz"), "wt") as fh:
        nj = 0
        for l in p.stdout.splitlines():
            if " long feed" in l: continue
            fh.write(red.sub("<blanked>", l) + "\n"); nj += 1
    prog(f"journal: {nj:,} lines")
except Exception as ex: prog(f"journal not read: {ex!r}")
# ---- the settings now (no credential name, no path)
try:
    cf = tomllib.load(open(os.path.join(ETC, "long.toml"), "rb"))
    bad = ("rpc", "url", "key", "wallet_file", "hot_config", "cred", "grpc", "endpoint", "secret", "token")
    ok = {k: v for k, v in cf.items() if not any(b in k.lower() for b in bad) and not (isinstance(v, str) and ("://" in v or v.startswith("cred:") or v.startswith("/")))}
    json.dump(ok, open(os.path.join(OUT, "config.json"), "w"), indent=1)
except Exception as ex: prog(f"config not read: {ex!r}")
for src, dst in (("/var/lib/rugsnipe-screen/sss/prices.json", "prices.json"), ("/var/lib/rugsnipe-screen/findclean/qqq.txt", "reports/qqq.txt"),
                 ("/var/lib/rugsnipe-screen/findclean/qqq_land.txt", "reports/qqq_land.txt"), ("/var/lib/rugsnipe-screen/sss/land.txt", "reports/land.txt"),
                 ("/var/lib/rugsnipe-screen/sss/exec.txt", "reports/exec.txt"), ("/var/lib/rugsnipe-screen/sss/live.txt", "reports/live.txt"),
                 ("/etc/rugsnipe/float-levels", "float-levels.txt")):
    try: shutil.copy(src, os.path.join(OUT, dst))
    except OSError: pass
try:
    st = subprocess.run(["/opt/rugsnipe/bin/rugsnipe-long", "status", "--config", os.path.join(ETC, "long.toml")], capture_output=True, text=True, timeout=120)
    open(os.path.join(OUT, "reports", "status.txt"), "w").write(st.stdout)
except Exception: pass

files = sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))


def lines():
    for f in files:
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt") as fh:
                for l in fh: yield l
        except (EOFError, OSError): continue


# ---- pass 1: wallet 4's and our own trades (which coins, when, in what)
WIN = {}; QM = {}; KIND = {}; W4SOL = []; n = 0
for l in lines():
    n += 1
    if n % 20_000_000 == 0: prog(f"pass 1: {n:,} lines, {len(WIN):,} coins of wallet 4 or ours")
    if W4 not in l and OURW not in l: continue
    try: r = json.loads(l)
    except Exception: continue
    if r.get("k") != "t" or r.get("user") not in (W4, OURW): continue
    t = float(r.get("ts") or 0)
    if not 1.7e9 < t < 1.9e9: continue
    m = r["mint"]; q = r.get("quote_mint") or SOLQ; QM.setdefault(m, q); tokc = q not in (SOLQ, WSOL)
    if r["user"] == W4 and not tokc and m not in MINE:
        W4SOL.append((m, r.get("n"), r.get("slot"), t, int(bool(r.get("is_buy"))), r.get("quote_amount") or r.get("sol") or 0, r.get("tok") or 0,
                      r.get("vtok") or 0, r.get("vquote") or r.get("vsol") or 0, r.get("sig") or ""))
        continue
    if not (tokc or m in MINE or r["user"] == OURW): continue
    KIND[m] = "token" if tokc else "sol"
    w = WIN.get(m)
    if w is None: WIN[m] = [t - PRE, t + POST]
    else: w[0] = min(w[0], t - PRE); w[1] = max(w[1], t + POST)
for m in MINE: WIN.setdefault(m, [0.0, 2e9])   # (a coin of qqq's book never seen with wallet 4 on the tape: everything of it)
prog(f"pass 1 done: {n:,} lines; {len(WIN):,} coins kept in full ({sum(k == 'token' for k in KIND.values()):,} token), "
     f"{len(W4SOL):,} trades of wallet 4 on its SOL coins")
with gzip.open(os.path.join(OUT, "w4_sol.csv.gz"), "wt") as fh:
    fh.write("mint,n,slot,ts,buy,quote_amount,tok,vtok,vquote,sig\n")
    for x in W4SOL: fh.write(",".join(str(v) for v in x) + "\n")

# ---- pass 2: every trade of those coins inside its window
IDX = {m: i for i, m in enumerate(sorted(WIN))}; CNT = collections.Counter(); CRE = {}; n = 0; kept = 0
with gzip.open(os.path.join(OUT, "tape_trades.csv.gz"), "wt") as fh:
    fh.write("coin,n,slot,ts,buy,user,quote_amount,tok,vtok,vquote,fee_bps,fee,creator_fee,sig\n")
    for l in lines():
        n += 1
        if n % 20_000_000 == 0: prog(f"pass 2: {n:,} lines, {kept:,} trades kept")
        i = l.find('"mint": "'); k = 9
        if i < 0: i = l.find('"mint":"'); k = 8
        if i < 0: continue
        m = l[i + k:l.find('"', i + k)]; w = WIN.get(m)
        if w is None: continue
        try: r = json.loads(l)
        except Exception: continue
        if r.get("k") == "c": CRE[m] = dict(ts=r.get("ts"), slot=r.get("slot"), creator=r.get("creator"), symbol=r.get("symbol"), quote_mint=r.get("quote_mint")); continue
        if r.get("k") != "t": continue
        t = float(r.get("ts") or 0)
        if not w[0] <= t <= w[1] or CNT[m] >= MAXR: continue
        u = r.get("user"); tag = "W" if u == W4 else "B" if u == OURW else (u or "")[:6]
        fh.write(f"{IDX[m]},{r.get('n')},{r.get('slot')},{r.get('ts')},{int(bool(r.get('is_buy')))},{tag},{r.get('quote_amount') if r.get('quote_amount') is not None else r.get('sol')},"
                 f"{r.get('tok')},{r.get('vtok')},{r.get('vquote') if r.get('vquote') is not None else r.get('vsol')},{r.get('fee_bps')},{r.get('fee')},{r.get('creator_fee')},"
                 f"{r.get('sig') if tag in ('W', 'B') else ''}\n")
        CNT[m] += 1; kept += 1
with gzip.open(os.path.join(OUT, "tape_coins.jsonl.gz"), "wt") as fh:
    for m, i in IDX.items():
        fh.write(json.dumps(dict(coin=i, mint=m, quote_mint=QM.get(m), kind=KIND.get(m), in_qqq_book=m in MINE, window=WIN[m], trades=CNT[m],
                                 capped=CNT[m] >= MAXR, create=CRE.get(m))) + "\n")
prog(f"pass 2 done: {kept:,} trades of {len(IDX):,} coins kept; tape files {len(files)}, first {os.path.basename(files[0]) if files else '-'}, "
     f"last {os.path.basename(files[-1]) if files else '-'}")
