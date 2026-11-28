# Nov 28 (the owner: "check for the other too", on following a wallet's quick sale): a floor and an exit together on one
# candidate's deep-test grid (SP/<run>/sp/exits_all/cand_<wallet8>), in sample.  python3 -I x6_combo.py GRID "label|floor|[tp,hold,sp,stall,its]" ...
import sys, json, numpy as np
d = sys.argv[1]; zi = np.load(d + ".npz"); zo = np.load(d + "_out.npz")
ax = json.loads(str(zi["axes"])); SH = tuple(zi["SH"])
print({k: v for k, v in ax.items() if k == "ITS"})
G = np.concatenate([zi["G"], zo["G"]]).astype(float); t = np.r_[zi["t"], zo["t"]]; sol = np.r_[zi["sol"], zo["sol"]]
w = np.r_[np.ones(len(zi["G"])), np.full(len(zo["G"]), float(zo["w"]))]; prem = np.r_[zi["prem"], zo["prem"]]
q = np.quantile(zi["t"], [0, .25, .5, .75, 1]); keep = (t >= q[0]) & (t <= q[4]); blk = np.clip(np.searchsorted(q[1:4], t, side="right"), 0, 3)
def idx(tp, hold, sp, st, its):
    sp = None if sp is None else list(sp)
    return np.ravel_multi_index((ax["TP"].index(tp), ax["HOLD"].index(hold), [None if x is None else list(x) for x in ax["SPS"]].index(sp), ax["STALL"].index(st), [list(x) for x in ax["ITS"]].index(list(its))), SH)
def show(lab, fl, e):
    m = keep & (sol >= fl - 1e-6) & (prem <= 1.5); v = G[m, e] * w[m]; b = blk[m]
    per = [v[b == i].sum() for i in range(4)]; n = w[m].sum(); k = max(1, round(0.02 * len(v))); wo = np.sort(v)[:-k].sum()
    print(f"  {lab:44s} " + " / ".join(f"{x:+6.2f}" for x in per) + f" = {sum(per):+6.2f} stakes on {n:5.0f} ({100*sum(per)/n:+.1f}% a copy), w/o 2% {wo:+.2f}, {sum(x>0 for x in per)}/4")
for a in sys.argv[2:]:
    lab, fl, *e = a.split("|"); show(lab, float(fl), idx(*json.loads(e[0])))
