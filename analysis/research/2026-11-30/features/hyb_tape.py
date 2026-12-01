# hyb_tape.py: the coins' state and the copied wallets' trade paths, read from the pump tape trade by trade. ONE copy of
# the code for the live helper (deploy/bin/rugsnipe-hybrid) and the screen (analysis/research/2026-12-01/sss/sss.py), so the
# run-or-dump model is taught on paths built exactly as the live helper builds them (Dec 1; the first live model was taught
# on features_lib.py's paths, where the copied wallet's own buy counted 0 tokens whenever its copy was the coin's first
# watch, so "the copied wallet's sold share" was empty there and set live).
# A path's row: (slot, seconds since its buy, trader (hashed), buy?, SOL, tokens, price over its price, fresh trader, known /
# good (1 / 2), the curve's virtual tokens and quote after the trade, the fee in bps, the quote token's SOL rate).
import collections, heapq
import numpy as np

uid = lambda w: hash(w) & 0x7FFFFFFFFFFFFFFF   # (compared only, within one process)
MAXN, MAXAGE = 1500, 1800


class Tape:
    def __init__(self, known, good, start):
        self.known, self.good, self.start = set(known), set(good), start   # start: the first tape time read (a coin is "whole"
        self.FS = {}; self.RECENTW = {}; self.GONE = set()                 # only if first seen 30 min after it)
        self.W = {}; self.BYMINT = collections.defaultdict(list)

    def fresh(self, r):
        lt = self.RECENTW.get(r["user"]); return lt is None or lt < r["ts"] - 7200

    def watch(self, r, key=None):
        """a copied wallet's buy: its path starts here, with the holders as they were before it"""
        m, u, t = r["mint"], r["user"], r["ts"]; key = key or (u, m)
        if key in self.W: return None
        s = self.FS.get(m); whole = s is not None and s["t0"] > self.start + 1800 and not s["reborn"] and s["bal"] is not None
        bal0 = {}
        if whole:
            bal0 = {uid(w): float(x) for x, w in heapq.nlargest(50, ((x, w) for w, x in s["bal"].items() if x > 0))}
        w = self.W[key] = dict(wallet=u, mint=m, t0=t, slot0=r["slot"], vta=r["vtok"], rows=[], bal0=bal0,
                               dev=uid(s["dev"]) if s else -1, bund={uid(w) for w in s["bund"]} if whole else set(),
                               done=set(), off=set())
        self.BYMINT[m].append(key)
        return w

    def add_row(self, r, fresh, rate):
        """the trade on every path of its coin (our own wallet's trades stay in)"""
        if rate is None: return
        t, u = r["ts"], r["user"]; q = (r["quote_amount"] or 0) * rate / 1e9
        for key in self.BYMINT.get(r["mint"], ()):
            w = self.W[key]
            if len(w["rows"]) >= MAXN or t - w["t0"] > MAXAGE: continue
            w["rows"].append((r["slot"], t - w["t0"], uid(u), bool(r["is_buy"]), q, float(r["tok"] or 0),
                              (w["vta"] / r["vtok"]) ** 2 if r["vtok"] else np.nan, 1 if fresh else 0,
                              (1 if u in self.known else 0) | (2 if u in self.good else 0), r["vtok"], r["vquote"],
                              (r["fee_bps"] or 0) + 1e4 * (r["creator_fee"] or 0) / max(1, r["quote_amount"] or 1), rate))

    def upd(self, r):
        """the coin's state after the trade: its creator (first trader), create-slot buyers, the holders by the tape's trades"""
        m, t, u = r["mint"], r["ts"], r["user"]
        s = self.FS.get(m)
        if s is None:
            s = self.FS[m] = dict(t0=t, dev=u, slot0=r["slot"], bund=set(), bal={}, tl=t, reborn=m in self.GONE)
        s["tl"] = t
        if r["is_buy"] and r["slot"] == s["slot0"]: s["bund"].add(u)
        b = s["bal"]; tok = r["tok"] or 0
        if b is not None:
            if r["is_buy"]: b[u] = b.get(u, 0.0) + tok
            else: b[u] = b.get(u, 0.0) - tok
        self.RECENTW[u] = t

    def drop(self, key):
        m = self.W.pop(key)["mint"]; self.BYMINT[m].remove(key)
        if not self.BYMINT[m]: del self.BYMINT[m]

    def prune(self, now, keep_s=2400):
        """coins quiet 2 h forget their holders, 6 h are dropped; paths older than keep_s are dropped"""
        for m in [m for m, s in self.FS.items() if s["tl"] < now - 7200 and s["bal"] is not None]: self.FS[m]["bal"] = None
        for m in [m for m, s in self.FS.items() if s["tl"] < now - 6 * 3600]: del self.FS[m]; self.GONE.add(m)
        for w in [w for w, lt in self.RECENTW.items() if lt < now - 7200]: del self.RECENTW[w]
        for k in [k for k, w in self.W.items() if w["t0"] < now - keep_s]: self.drop(k)

    def handle(self, r, rate):
        """one trade after any watch() it starts, in the live helper's order: fresh (before the trade), the rows, the state"""
        fr = self.fresh(r); self.add_row(r, fr, rate); self.upd(r)
