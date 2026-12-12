#!/bin/bash
# step 6 from the cache only (Helius out of credits), then qqq's replay at LAND 0 and 1, then deep.py with Dec 5-12
: "${SP:?set SP to the scratchpad (CLAUDE.md, Datasets)}"; cd "$SP"   # q2/bin/ = the scripts of this folder
export HELIUS_URL=$(cat dec8/.helius_url) CACHE_ONLY=1
python3 -I q2/bin/helweek_cached.py q2/w4old 2026-11-14 2026-12-05 H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:0.1:tok H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:1.0:sol > q2/w4old/h_cached.log 2>&1 || { echo "FAILED helweek_cached"; exit 1; }
rm -rf q2/tape_old_all && cp -r q2/w4old/tape q2/tape_old_all && echo "TAPE written"
unset HELIUS_URL CACHE_ONLY
for L in 0 1; do
  mkdir -p q2/d_oldall_L$L && cp q2/d_old01_L$L/pools.json q2/d_oldall_L$L/
  LAND=$L TPS=2,2.5,3,3.5,4,5,6,none STAKE=0.5 PRICES=q2/w4old/prices.json python3 -I q2/bin/qqqdeep.py q2/tape_old_all q2/d_oldall_L$L H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:all:0.1:qqq > q2/d_oldall_L$L.log 2>&1 &
done
wait
ls q2/d_oldall_L0/qqqexit.pkl q2/d_oldall_L1/qqqexit.pkl || { echo "FAILED replay"; exit 1; }
echo "REPLAY done"
python3 -I q2/bin/deep.py q2/d_oldall_L0/qqqexit.pkl,q2/d_new2_L0/qqqexit.pkl q2/d_oldall_L1/qqqexit.pkl,q2/d_new2_L1/qqqexit.pkl > q2/deep_4w_oldsol.txt 2>&1 && echo "DEEP done" || echo "FAILED deep"
