# hpcore.py: a buy's size in SOL at the token's price IN THE HOUR OF THE BUY (GeckoTerminal for the token, CoinGecko for SOL), from its
# size at the Jupiter price of the day (helweek's / qqqfast's prices.json): the line "its buys of 1.3+ SOL" as the bot drew it live.
import bisect, json
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
def load(hp_json, sol_cg_json, prices_json):
    HP = {q: sorted(L) for q, L in json.load(open(hp_json)).items() if L}
    S = sorted((int(t / 1000), p) for t, p in json.load(open(sol_cg_json))["prices"])
    P = json.load(open(prices_json)); su = P[WSOL]["usdPrice"]
    def at(L, t):
        i = bisect.bisect_right([a for a, _ in L], t) - 1
        return L[max(i, 0)][1], i >= 0
    def ratio(q, t):
        """(the token's SOL price in the buy's hour) / (its SOL price in prices.json); None when the history does not cover it"""
        if q in (SOLQ, WSOL): return 1.0
        if q not in HP or not (P.get(q) or {}).get("usdPrice"): return None
        u, ok = at(HP[q], t)
        if not ok: return None
        s, _ = at(S, t)
        return (u / s) / (P[q]["usdPrice"] / su)
    return ratio
