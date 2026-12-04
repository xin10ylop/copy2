#!/usr/bin/env python3
# execaudit.py (`sss exec [HOURS] [unit ...]`; Dec 4, the owner: "and an audit for the bot execution too"): does the live bot do what
# the tests assume? For each running unit, the last HOURS (default 24) of its journal, its closed trades and the raw tape, five checks:
#   1. UP: its restarts and feed sessions lost in the window (a buy made while it is down is never seen);
#   2. THE FUNNEL: every first buy of a coin its wallet made on the tape in the unit's slice since the unit copies that wallet, and what
#      the bot did with it: bought, refused on chain, skipped by a rule (which), cannot buy (no float / no price), or NOT SEEN (no line
#      in the journal at all: the feed or the bot missed it);
#   3. THE BUY: our buy's transaction found on the tape by its signature: how many slots after its buy it landed, and the price we
#      bought into over the price its buy left, against the test's entry (the price at the end of its slot);
#   4. THE SALE: the unit's rules as it ran them (take profit, timer, sell pressure, from its own start lines) replayed on the tape's
#      trades after our buy, the sale filled at the first trade one slot after the rule fires (the tests' rule), against our real sale
#      found by its signature: the same rule? how many slots from the test's fill? the price we sold into against the test's?
#   5. THE COSTS: buys refused on chain, and copies sold by the take profit in their first second (bought over the target).
# Prices are multiples of the price its buy left, from the curve's reserves on the tape (as units.py). Not checked: a coin that left
# its curve (its pool trades are not on this tape), and token coins' float legs.
#   sudo /opt/rugsnipe/rvenv/bin/python -I execaudit.py /var/lib/rugsnipe-screen/sss [HOURS] [/etc/rugsnipe] [/var/lib/rugsnipe-tape] [unit ...]
import collections, datetime as dt, glob, gzip, json, os, re, statistics as st_, subprocess, sys, time, tomllib

OUT = sys.argv[1]; H = float(sys.argv[2]) if len(sys.argv) > 2 else 24.0
ETC = sys.argv[3] if len(sys.argv) > 3 else "/etc/rugsnipe"; TAPE = sys.argv[4] if len(sys.argv) > 4 else "/var/lib/rugsnipe-tape"
ONLY = set(sys.argv[5:]); NOW = float(os.environ.get("NOW", 0)) or time.time(); since = NOW - H * 3600
JDIR = os.environ.get("JOURNAL_DIR")   # (tests: UNIT.log files in journalctl's short-unix format instead of journalctl)
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
RATE = {SOLQ: 1.0, WSOL: 1.0}
try:
    pr_ = json.load(open(os.path.join(OUT, "prices.json"))); su = (pr_.get(WSOL) or {}).get("usdPrice")
    for q, v in pr_.items():
        if su and v and v.get("usdPrice") and v.get("decimals") is not None: RATE[q] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
except Exception: pass
utc = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%m-%d %H:%M:%S")


def journal(unit):
    """the unit's journal lines in the window: (unix time, message)"""
    try:
        if JDIR: txt = open(os.path.join(JDIR, unit + ".log")).read()
        else: txt = subprocess.run(["journalctl", "-u", "rugsnipe-" + unit, "-o", "short-unix", "--no-pager", "--since", f"-{int(H) + 1}h"],
                                   capture_output=True, text=True, timeout=900).stdout
    except Exception: return []
    out = []
    for l in txt.splitlines():
        a, _, rest = l.partition(" "); b = rest.find("]: ")
        try: t = float(a)
        except ValueError: continue
        if b >= 0 and t >= since: out.append((t, rest[b + 3:]))
    return out


RE_START = re.compile(r"long start: .*? copy (\S+) min_sol (\S+) stake \S+ SOL tp (\S+)x stop \S+x hold (\d+)s sell_pressure \[([^\]]*)\]")
RE_BUY = re.compile(r"long buy #(\d+)(?: \(dip\))? (\S{8}) .*? seen at its slot \+(\d+)")
RE_FILL = re.compile(r"long fill #(\d+) \S+ tokens \d+ paid .*?\(vs its price ([+-][\d.]+)%\)")
RE_SKIP = re.compile(r"long skip (\S{8})[^:]*: (.*)")
RE_FAIL = re.compile(r"long buy-(failed|dropped) #(\d+) (\S{8})(?: cost (\S+))?")
RE_SELL = re.compile(r"long sell #(\d+) \S+ (\S+) at ([\d.]+)x try (\d+)")


def group(why):
    for k, g in (("max_open", "slot busy (max_open)"), ("second buy", "its second buy"), ("held by the other", "another unit holds it"),
                 ("claimed by another", "another unit holds it"), ("already ours", "already ours"), ("route:", "cannot buy: no float reaches it"),
                 ("no SOL value", "cannot buy: no float reaches it"), ("no price for the float", "cannot buy: no float reaches it"),
                 ("under the stake", "float under the stake"), ("SOL balance", "NOT ENOUGH SOL"), ("daily stop", "daily stop"),
                 ("KILL", "unit off"), ("mode off", "unit off"), ("curve complete", "curve complete"), ("fee tier", "fee tier")):
        if k in why: return g
    return "other: " + why[:40]


# ---- the units
CMD = {}
try:
    for x in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../2026-11-20/tape_screen/run_screen.sh")).read().split("RUNNING_UNITS=", 1)[1].split()[0].split(","):
        a, _, b = x.partition(":"); CMD[b] = a
except Exception: pass
UNITS = []
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    if ONLY and n not in ONLY and CMD.get(n) not in ONLY: continue
    if not cf.get("copy_wallet"): continue
    if not ONLY and not JDIR and subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode != 0: continue
    J = journal(n); w = cf["copy_wallet"]
    starts = [(t, m.group(1), float(m.group(3)), int(m.group(4)), [int(x) for x in m.group(5).replace(" ", "").split(",") if x])
              for t, s in J for m in [RE_START.search(s)] if m]
    t0 = since   # (the unit copies this wallet since: the first of its last starts in a row with it)
    for t, cw, *_ in reversed(starts):
        if cw != w: break
        t0 = t
    if all(cw == w for _, cw, *_ in starts):
        # (no start with another wallet in the window: it copied this one before it too, if it ran before its first start here;
        # a unit with no journal line before that start was not running: Dec 4, the slots started 14:08 UTC)
        t0 = since if (not starts or any(t < starts[0][0] - 5 for t, _ in J)) else starts[0][0]
    T = []
    try:
        for l in open(os.path.join(cf.get("state_dir", f"/var/lib/rugsnipe-{n}"), "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            # (Dec 4: a closed position's tokens are zeroed at its sale: the filter is its state and its buy's signature)
            if p.get("paper") or p.get("dropped") or not p.get("closed_ms") or p["closed_ms"] / 1000 < since: continue
            if str(p.get("state") or "closed").lower() != "closed" or not p.get("buy_sig"): continue
            T.append(p)
    except OSError: pass
    UNITS.append(dict(n=n, cf=cf, w=w, J=J, starts=starts, t0=t0, T=T))
if not UNITS: sys.exit("no unit to audit")
UW = {u["w"] for u in UNITS}; MINTS = {p["mint"] for u in UNITS for p in u["T"]}
# (Dec 5, the owner on 9 of 10 buys refused by the 1.15x cap: would the TEST have bought those coins? The coins of the buys refused on
# chain, by their 8 letters in the journal, read from the tape too)
FAIL8 = set()
for u in UNITS:
    b8 = {}; fl8 = set()
    for t, s in u["J"]:
        m = RE_BUY.search(s)
        if m: b8[int(m.group(1))] = m.group(2); continue
        m = RE_FAIL.search(s)
        if m and m.group(1) == "failed": fl8.add(int(m.group(2)))
    FAIL8 |= {b8[i] for i in fl8 if i in b8}

# ---- the tape: every trade of the coins we traded, and every buy of the wallets we copy
ROWS = collections.defaultdict(list)   # coin -> rows in tape order
WB = collections.defaultdict(list)     # wallet -> its buys (ts, coin, quote token, quote amount)
MADE = {}                              # coin -> the wallet of ours that created it (the tape's create events)


def field(l, key):
    a = l.find(key)
    if a < 0: return None
    a = l.find('"', a + len(key)); return None if a < 0 else l[a + 1:l.find('"', a + 1)]


k_ = 0
for f in sorted(glob.glob(os.path.join(TAPE, "tape_*.jsonl*"))):
    try: h = dt.datetime.strptime(os.path.basename(f).split("_")[1], "%Y%m%d%H").replace(tzinfo=dt.timezone.utc).timestamp()
    except Exception: continue
    if h + 3600 < since - 60 or h > NOW + 3600: continue
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                m = field(l, '"mint":'); u = field(l, '"user":')
                if '"k": "c"' in l or '"k":"c"' in l:
                    c_ = field(l, '"creator":')
                    if c_ in UW: MADE[m] = c_
                    continue
                if m not in MINTS and u not in UW and (m or "")[:8] not in FAIL8: continue
                try: r = json.loads(l)
                except Exception: continue
                if "is_buy" not in r or not r.get("tok"): continue
                k_ += 1
                if m in MINTS or m[:8] in FAIL8:
                    ROWS[m].append(dict(k=k_, slot=int(r.get("slot") or 0), ts=float(r.get("ts") or 0), user=r.get("user"), buy=bool(r["is_buy"]),
                                        vt=float(r.get("vtok") or 0), sig=r.get("sig"), bps=float(r.get("fee_bps") or 0)))
                if u in UW and r["is_buy"]: WB[u].append((float(r.get("ts") or 0), r["mint"], r.get("quote_mint"), float(r.get("quote_amount") or 0)))
    except (EOFError, OSError): pass
for m in ROWS: ROWS[m].sort(key=lambda r: (r["slot"], r["k"]))


def first(xs, pred):
    return next((i for i, x in enumerate(xs) if pred(x)), None)


def med(xs):
    xs = [x for x in xs if x is not None and x == x]; return st_.median(xs) if xs else float("nan")


def mean(xs):
    xs = [x for x in xs if x is not None and x == x]; return sum(xs) / len(xs) if xs else float("nan")


def cnt(c, order=None):
    return ", ".join(f"{k} {v}" for k, v in (sorted(c.items()) if order is None else c.most_common())) or "none"


print(f"THE BOT'S EXECUTION, the last {H:g} h ({utc(since)} to {utc(NOW)} UTC): the journal and the closed trades of each unit against the "
      f"raw tape ({TAPE}). Prices are multiples of the price its buy left. The tests buy at the end of its slot and sell at the first trade "
      f"one slot after a rule fires: the bot matches them when its buys land in its slot or the next, and its sales land in the slot the "
      f"test fills in, at about the same price.")
TOT = collections.Counter(); TF = collections.Counter(); BL = collections.Counter(); SL = collections.Counter()
EN = []; RT = []; SAME = [0, 0]; UNSEEN = []; SOLQ_ = 0.0
for u in UNITS:
    n, cf, w, J, T = u["n"], u["cf"], u["w"], u["J"], u["T"]; fl = float(cf.get("min_sol", 0.5))
    cs, ct = bool(cf.get("copy_sol_coins", False)), bool(cf.get("copy_token_coins", True)); stake = float(cf.get("stake_sol", 0.25))
    print(f"\n   {CMD.get(n, '')} {n} ({w[:8]}; it copies this wallet since {utc(u['t0'])} UTC in this window)")
    # 1. up
    drops = [t for t, s in J if "session ended" in s]
    print(f"      1. UP: started {len(u['starts'])} time(s) in the window" + (f" ({', '.join(utc(t)[6:] for t, *_ in u['starts'][-6:])} UTC)" if u["starts"] else "")
          + f"; feed sessions lost: {len(drops)}" + (f" ({', '.join(utc(t)[6:] for t in drops[-6:])})" if drops else ""))
    # the journal by coin
    buys = {}; skips = collections.defaultdict(list); fill = {}; fail = {}; sell = {}
    for t, s in J:
        m = RE_BUY.search(s)
        if m: buys[int(m.group(1))] = (t, m.group(2), int(m.group(3))); continue
        m = RE_FILL.search(s)
        if m: fill[int(m.group(1))] = 1 + float(m.group(2)) / 100; continue
        m = RE_FAIL.search(s)
        if m: fail[int(m.group(2))] = (m.group(1), abs(float(m.group(4) or 0))); continue
        m = RE_SELL.search(s)
        if m: sell.setdefault(int(m.group(1)), (t, m.group(2), float(m.group(3)), int(m.group(4)))); continue
        m = RE_SKIP.search(s)
        if m and t >= u["t0"]: skips[m.group(1)].append(m.group(2))
    by8 = collections.defaultdict(list)
    for i, (t, m8, lag) in buys.items():
        if t >= u["t0"]: by8[m8].append(i)
    # 2. the funnel
    F = collections.Counter(); seen_c = set(); miss = []; REF = []; cap = 1 + float(cf.get("max_premium", 0.25))
    for ts, mint, q, qa in sorted(WB.get(w, [])):
        if ts < u["t0"] or (w, mint) in seen_c: continue
        seen_c.add((w, mint)); sc = q in (SOLQ, WSOL)
        if not (cs if sc else ct): continue
        rt = RATE.get(q); v = qa * rt / 1e9 if rt else None
        if v is not None and v < fl * 1.03: continue   # (3% over the floor: a buy at the floor reads a hair under it in the bot)
        F["its buys in our slice"] += 1; m8 = mint[:8]
        if by8.get(m8):
            i = by8[m8][0]; k = "bought" if i in fill or i not in fail else ("refused on chain" if fail[i][0] == "failed" else "never landed")
            if k == "refused on chain":   # the test's entry for this coin: the price at the end of its slot, over the price its buy left
                R = ROWS.get(mint, []); ii = first(R, lambda r: r["user"] == w and r["buy"])
                if ii is not None and R[ii]["vt"]:
                    vta = R[ii]["vt"]; sl0 = R[ii]["slot"]; j = max(x for x, r in enumerate(R) if r["slot"] == sl0)
                    nx = first(R, lambda r: r["slot"] > sl0)
                    pj = (vta / R[j]["vt"]) ** 2 if R[j]["vt"] else float("nan")
                    pn = (vta / R[nx]["vt"]) ** 2 if nx is not None and R[nx]["vt"] else float("nan")
                    ob = sum(1 for r in R[ii + 1:j + 1] if r["buy"] and r["user"] != w)
                    REF.append((ts, m8, v, pj, pn, ob, MADE.get(mint) == w, R[nx]["slot"] - sl0 if nx is not None else None))
                else: REF.append((ts, m8, v, None, None, None, MADE.get(mint) == w, None))
        elif skips.get(m8):
            g = [group(x) for x in skips[m8]]; k = next((x for x in g if x != "its second buy"), g[0])
        elif MADE.get(mint) == w: k = "NOT SEEN, its own new coin"; miss.append((ts, m8, v, "it created this coin: its buy is in the coin's creation"))
        else: k = "NOT SEEN"; miss.append((ts, m8, v, ""))
        F[k] += 1
    tot_ = F.pop("its buys in our slice", 0)
    print(f"      2. THE FUNNEL: {tot_} first buys of its slice on the tape -> " + (cnt(F, 1) if tot_ else "nothing to copy"))
    for ts, m8, v, why in miss[:8]: print(f"            NOT SEEN: {utc(ts)} UTC {m8} its {'?' if v is None else round(v, 3)} SOL" + (f" ({why})" if why else ""))
    TF["its buys in our slice"] += tot_; TF.update(F); UNSEEN += [(n, *x) for x in miss]
    if REF:
        ok_ = [r for r in REF if r[3] is not None]; tb = sum(1 for r in ok_ if r[3] <= cap + 1e-9)
        print(f"         REFUSED ON CHAIN, against the test ({len(REF)}; the cap {cap:.2f}x the price its buy left): the test's entry, the end "
              f"of its slot, under the cap on {tb} of {len(ok_)} (the test counts those as copies), over on {len(ok_) - tb} (the test refuses "
              f"them too){'' if len(ok_) == len(REF) else f'; {len(REF) - len(ok_)} not found on the tape'}")
        for ts, m8, v, pj, pn, ob, made, dsl in REF[:10]:
            print(f"            {utc(ts)} UTC {m8} its {'?' if v is None else round(v, 3)} SOL: "
                  + ("not on the tape" if pj is None else f"end of its slot {pj:.2f}x ({ob} other buys after it in its slot), "
                     f"the next trade {'-' if pn != pn else f'{pn:.2f}x'} ({'-' if dsl is None else f'+{dsl}'} slot)")
                  + (", its own new coin" if made else ""))
        TOT["refused, the test bought"] += tb; TOT["refused, the test refused too"] += len(ok_) - tb
    # 3 + 4. each closed trade on the tape
    bl = collections.Counter(); en = []; rows = []
    for p in sorted(T, key=lambda p: p["closed_ms"]):
        R = ROWS.get(p["mint"], []); seen = (p.get("seen_ms") or 0) / 1000
        ii = first(R, lambda r: r["sig"] == p.get("its_sig"))
        if ii is None: ii = first(R, lambda r: r["user"] == w and r["buy"] and abs(r["slot"] - (p.get("its_slot") or 0)) <= 2)
        ib = first(R, lambda r: r["sig"] == p.get("buy_sig"))
        if ii is None or ib is None or not R[ii]["vt"]: TOT["trades not found on the tape"] += 1; continue
        vta = R[ii]["vt"]; pr = [(vta / r["vt"]) ** 2 if r["vt"] else float("nan") for r in R]
        lag = R[ib]["slot"] - R[ii]["slot"]; bl[min(lag, 3)] += 1
        j = max(i for i, r in enumerate(R) if r["slot"] == R[ii]["slot"]); live_e = pr[ib - 1] if ib > ii else 1.0; test_e = pr[j]
        en.append(live_e / test_e if test_e else None)
        # the rules it ran with (its last start before the trade), on the trades after our buy
        s_ = [x for x in u["starts"] if x[0] <= seen]; tp, tm, ps = (s_[-1][2], s_[-1][3], s_[-1][4]) if s_ else (
            float(cf.get("take_profit", 99)), int(cf.get("max_hold_s", 1790)), list(cf.get("sell_pressure") or []))
        A = list(range(ib + 1, len(R)))
        if not A: continue
        t_its = R[ii]["ts"]; ar = [R[i]["ts"] - t_its for i in A]
        g = {}
        g["take_profit"] = first(A, lambda i: pr[i] >= tp)
        g["time"] = first(A, lambda i: R[i]["ts"] - t_its >= tm)
        if len(ps) == 3:
            od = [0 if R[i]["user"] in (w, R[ib]["user"]) else (-1 if R[i]["buy"] else 1) for i in A]   # (+1 = a sale by another trader)
            for x in range(len(A)):
                if ar[x] < ps[2]: continue
                if sum(od[y] for y in range(x + 1) if ar[x] - ar[y] <= ps[1]) >= ps[0]: g["sell_pressure"] = x; break
        g = {k: v for k, v in g.items() if v is not None}
        isale = first(R, lambda r: r["sig"] in (p.get("sell_sigs") or []))
        rs = str(p.get("reason") or "?"); rs = {"tp": "take_profit"}.get(rs, rs)   # (closed.jsonl says tp, the journal take_profit)
        if isale is None or isale <= ib: TOT["sales not on the curve's tape (" + rs + ")"] += 1; continue
        live_x = pr[isale - 1]; row = dict(mint=p["mint"], t=seen, rs=rs, live_x=live_x, e=fill.get(p.get("id")) or live_e, st=(p.get("stake_lamports") or 0) / 1e9 or stake,
                                            net=(p.get("net_lamports") or 0) / 1e9, sl=None, test_x=None, rule=None, tp=tp)
        if g:
            rule = min(g, key=g.get); x = g[rule]; sx = R[A[x]]["slot"]
            f_ = first(A, lambda i: R[i]["slot"] > sx and i != isale); f_ = len(A) - 1 if f_ is None else f_
            row.update(rule=rule, test_x=pr[A[f_]], sl=R[isale]["slot"] - R[A[f_]]["slot"])
        rows.append(row)
    if bl:
        e_ = [x for x in en if x]
        print(f"      3. THE BUY ({sum(bl.values())} on the tape): landed in its slot: {bl[0]}; 1 slot later: {bl[1]}; 2 later: {bl[2]}; 3+: {bl[3]}. The price we "
              f"bought into over the test's entry (the end of its slot): median {med(e_):.3f}x, mean {mean(e_):.3f}x (over 1 = dearer than the tests assume)")
        BL.update(bl); EN += e_
    if rows:
        ok = [r for r in rows if r["rule"]]; same = [r for r in ok if r["rule"] == r["rs"]]
        sl = collections.Counter(max(-2, min(3, r["sl"])) for r in same)
        rt = [r["live_x"] / r["test_x"] for r in same if r["test_x"]]
        dsol = sum(r["st"] * (r["live_x"] - r["test_x"]) / r["e"] for r in same if r["test_x"] and r["e"])
        print(f"      4. THE SALE ({len(rows)} on the tape, real {sum(r['net'] for r in rows):+.4f} SOL): the same rule as the tape's replay on {len(same)} of {len(ok)}"
              + (f"; of those, slots from the test's fill: " + ", ".join(f"{k:+d}: {v}" for k, v in sorted(sl.items()))
                 + f"; the price we sold into over the test's: median {med(rt):.3f}x, mean {mean(rt):.3f}x, worth {dsol:+.4f} SOL (over 1 / plus = we did better)" if same else ""))
        dif = collections.Counter(f"bot {r['rs']} / tape {r['rule']}" for r in ok if r["rule"] != r["rs"])
        if dif: print(f"            a different rule: " + cnt(dif, 1))
        for r in sorted(same, key=lambda r: r["live_x"] / r["test_x"] if r["test_x"] else 1)[:3]:
            if r["test_x"] and r["live_x"] / r["test_x"] < 0.8:
                print(f"            a bad landing: {utc(r['t'])} UTC {r['mint'][:8]} {r['rs']}: sold into {r['live_x']:.2f}x, the test's fill {r['test_x']:.2f}x, {r['sl']:+d} slots, real {r['net']:+.4f} SOL")
        SL.update(sl); RT += rt; SAME[0] += len(same); SAME[1] += len(ok); SOLQ_ += dsol
    # 5. the costs
    fc = [c for k, c in fail.values() if k == "failed"]
    inst = [(i, s) for i, s in sell.items() if s[1] == "take_profit" and i in buys and s[0] - buys[i][0] <= 1.5]
    print(f"      5. THE COSTS: {len(fc)} buys refused on chain ({-sum(fc):+.4f} SOL), {sum(1 for k, c in fail.values() if k == 'dropped')} never landed; "
          f"{len(inst)} copies sold by the take profit within 1.5 s of their buy; sales that needed a second try: {sum(1 for s in sell.values() if s[3] > 0)}")
    TOT["refused"] += len(fc); TOT["refused SOL"] += sum(fc); TOT["instant"] += len(inst); TOT["closed trades"] += len(T)

tf = TF.pop("its buys in our slice", 0)
print(f"\nALL THE UNITS ABOVE")
print(f"   THE FUNNEL: {tf} first buys of their slices on the tape -> " + cnt(TF, 1))
print(f"   THE BUY: landed in its slot: {BL[0]}; 1 slot later: {BL[1]}; 2 later: {BL[2]}; 3+: {BL[3]}. The price we bought into over the test's entry: "
      f"median {med(EN):.3f}x, mean {mean(EN):.3f}x")
print(f"   THE SALE: the same rule as the tape's replay on {SAME[0]} of {SAME[1]}; slots from the test's fill: "
      + (", ".join(f"{k:+d}: {v}" for k, v in sorted(SL.items())) or "none")
      + f"; the price we sold into over the test's: median {med(RT):.3f}x, mean {mean(RT):.3f}x, worth {SOLQ_:+.4f} SOL")
print(f"   THE COSTS: {TOT['refused']} buys refused ({-TOT['refused SOL']:+.4f} SOL), {TOT['instant']} instant take-profit sales; "
      f"{TOT['closed trades']} closed trades" + "".join(f"; {k}: {v}" for k, v in TOT.items() if k.startswith(("trades not", "sales not", "refused,"))))
print("   HOW TO READ IT: NOT SEEN buys are the feed's or the bot's misses (\"its own new coin\": the wallet created the coin and bought in the same transaction, which the bot's buy detector does not read) (check the times against 1. UP); buys landing 2+ slots late or "
      "bought well over the test's entry make live dearer than the tests; sales in the test's slot (0) or a slot around it at about its "
      "price (1.00x) mean the tests price our exits fairly; a mean under 1 is SOL the tests promise and the chain does not pay.")
