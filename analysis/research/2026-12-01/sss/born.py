#!/usr/bin/env python3
# born.py (Dec 4; the owner: "add filters to be close to qqq, the time he buys into coins"): each coin's create time, from the tape's
# create events only (a line without "k":"c" is skipped unparsed), for every coin in the saved copies of sss find's parts. Writes
# FIND_DIR/born.json {mint: unix time}; forward.py reads it (BORN=) for the coin's age at each wallet's buy.
#   sudo /opt/rugsnipe/rvenv/bin/python -I born.py /var/lib/rugsnipe-tape FIND_DIR
import glob, gzip, json, os, pickle, sys, time

TAPE, FD = sys.argv[1], sys.argv[2]; T0 = time.time()
want = set()
for f in sorted(glob.glob(os.path.join(FD, "part_*", "copies.pkl"))):
    try:
        with open(f, "rb") as fh: want.update(c["mint"] for c in pickle.load(fh)["copies"])
    except Exception as ex: print(f"{f}: {ex!r}", flush=True)
print(f"{len(want):,} coins in the saved copies", flush=True)
B = {}
for f in sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f)):
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                if '"k":"c"' not in l: continue
                try: r = json.loads(l)
                except Exception: continue
                m = r.get("mint")
                if m in want and m not in B and 1.7e9 < (r.get("ts") or 0) < 1.9e9: B[m] = r["ts"]
    except (EOFError, OSError): pass
json.dump(B, open(os.path.join(FD, "born.json"), "w"))
print(f"done in {(time.time() - T0) / 60:.1f} min: {len(B):,} of {len(want):,} coins have their create event on the tape "
      f"(the rest were born before it began)", flush=True)
