#!/bin/bash
# the same downloads, the answers first: this week's token coins (running), the 3 weeks before at 1.3+ then 1.0+, this week's SOL coins 1.0+,
# then the rest (older token buys under 1.0, older SOL coins 1.0+); each step reuses the cache
: "${SP:?SP = the session scratchpad (CLAUDE.md, Datasets)}"; H=analysis/research/2026-12-01/sss/helweek.py   # (run there as dec8/bin/helweek.py, the same file)
cd "$SP"; export HELIUS_URL=$(cat dec8/.helius_url) AT_ONCE=6
while pgrep -f "[h]elweek.py q2/w4sol 2026-12-05 2026-12-12T00:38 H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:0.1:tok$" > /dev/null; do sleep 10; done; echo "STEP 1 done: Dec 5-12 token coins"
python3 -I dec8/bin/helweek.py q2/w4old 2026-11-14 2026-12-05 H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:1.3:tok > q2/w4old/h_13.log 2>&1 && echo "STEP 2 done: Nov 14 - Dec 5 token coins 1.3+"
python3 -I dec8/bin/helweek.py q2/w4old 2026-11-14 2026-12-05 H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:1.0:tok > q2/w4old/h_10.log 2>&1 && echo "STEP 3 done: Nov 14 - Dec 5 token coins 1.0+"
python3 -I dec8/bin/helweek.py q2/w4sol 2026-12-05 2026-12-12T00:38 H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:0.1:tok H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:1.0:sol > q2/w4sol/h_all.log 2>&1 && echo "STEP 4 done: Dec 5-12 SOL coins 1.0+"
python3 -I dec8/bin/helweek.py q2/w4old 2026-11-14 2026-12-05 H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:0.1:tok > q2/w4old/h_tok.log 2>&1 && echo "STEP 5 done: Nov 14 - Dec 5 token coins 0.1+"
python3 -I dec8/bin/helweek.py q2/w4old 2026-11-14 2026-12-05 H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:0.1:tok H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:1.0:sol > q2/w4old/h_all.log 2>&1 && echo "STEP 6 done: Nov 14 - Dec 5 SOL coins 1.0+"
