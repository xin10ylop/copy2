//! The loop: triggers, fills, exits and the book. One thread; the feed and
//! the oracle run on their own. Chain reads (blockhash, statuses, a new
//! quote token's pool) are blocking RPC calls on this thread, tens of ms
//! each.
//!
//! **Accounting is chain-true on a real position**: its result is the sum
//! of our wallet's lamport changes over its transactions (buy, sells, the
//! failed ones) plus the anchor's token changes valued at the oracle price
//! when the anchor is a float. A paper position is priced on the live curve
//! with our tokens added (the curve as it would be with us in it), the
//! route's other hops at its own fill's rate, and the fees we would pay.

use crate::chain::{Blockhashes, Rpc};
use crate::config::{LongCfg, Mode};
use crate::detect::{self, Seen, Trigger};
use crate::feed::{FeedHandle, FeedMsg, Src};
use crate::oracle::{now_ms, Oracle};
use crate::pos::{self, Book, Position, Reason, State};
use crate::route;
use crate::send::Out;
use crate::txb::{self, Fees};
use crate::txlite::TxLite;
use pump_codec::constants as c;
use pump_codec::Pubkey;
use rugsnipe_tx::senders::VariantKind;
use rugsnipe_tx::signer::HotSigner;
use std::collections::{BTreeSet, HashMap};
use std::io::Write as _;
use std::path::PathBuf;
use std::sync::mpsc;
use std::time::Duration;

/// Pump's curve fee on coins priced in other tokens (estimate for bounds
/// and paper; the real fee is in the chain-true result).
const CURVE_FEE_BPS: u32 = 125;
/// A buy not seen landed after this is asked for by signature.
const BUY_WAIT_MS: u64 = 20_000;
const SELL_WAIT_MS: u64 = 15_000;
/// An unseen transaction is asked for at most this often (2026-10-28: it
/// was asked for on every tick, a blocking call several times a second).
const CHASE_EVERY_MS: u64 = 2_500;
/// A transaction not seen this long after its send is given up (the
/// blockhash is past its life).
const DROP_AFTER_MS: u64 = 90_000;
/// A cached blockhash older than this is not used.
const BLOCKHASH_MAX_AGE_MS: u64 = 20_000;

pub struct Engine {
    pub cfg: LongCfg,
    me: Pubkey,
    signer: Option<HotSigner>,
    rpc: Rpc,
    /// Refreshed on its own thread in real mode (`set_blockhashes`).
    bh: Blockhashes,
    oracle: Oracle,
    out_buy: Option<Out>,
    out_sell: Option<Out>,
    feed: Option<FeedHandle>,
    pub book: Book,
    book_path: PathBuf,
    closed_path: PathBuf,
    /// The result of every closed trade in `closed.jsonl` (lamports), real
    /// and paper apart: read once at the start, then each close added as it
    /// is written there. The total stop's count (`total_stop_sol`): the book
    /// forgets a closed position after 3 days.
    total_real: i64,
    total_paper: i64,
    anchors: Vec<Pubkey>,
    copy: Pubkey,
    slot: u64,
    blockhash: Option<([u8; 32], u64)>,
    its_bought: HashMap<Pubkey, u64>,
    sol_balance: u64,
    floats: HashMap<Pubkey, u64>,
    last_refresh_ms: u64,
    /// The last look into `SELL/` (the hybrid exit's files), at most every 100 ms.
    last_hybrid_ms: u64,
    last_save_ms: u64,
    watched: BTreeSet<Pubkey>,
    /// The dip entry (`dip_drop`): its buys waiting for the dip, each with its deadline (unix ms).
    pub dips: Vec<(Trigger, u64)>,
    /// A dip that fired: `on_trigger` buys it at once (not a second buy of its own).
    dip_go: Option<Pubkey>,
    buyback_rr: usize,
    /// The ladder detector (`cfg.ladder.enabled`): every pump launch's create slot.
    ladder: Option<crate::ladder::Ladder>,
    /// The other units on this wallet (`cfg.other_state_dirs`): each one's positions
    /// file, its modification time when last read, and the coins it held then.
    others: Vec<Other>,
    /// The units' shared name for this wallet's group (a hash of every state dir in it: the
    /// same in each unit, as each config lists the others), when there are others.
    claim_key: Option<u64>,
    /// The coins this unit claimed before its buy, each held until its expiry (`claim`).
    claims: Vec<(Pubkey, Claim, u64)>,
}

/// A coin's claim: a Unix socket bound to an abstract name the units of a group share
/// (one bind of a name at a time, system-wide: atomic, and no shared folder needed, which
/// the units' sandbox would not allow). Dropping it frees the name.
#[cfg(target_os = "linux")]
type Claim = std::os::unix::net::UnixDatagram;
#[cfg(not(target_os = "linux"))]
type Claim = ();

/// A claim outlives the buy's send by far: by then the positions file says the coin is ours.
const CLAIM_MS: u64 = 600_000;

/// Another unit trading from the same wallet, read from its positions file.
struct Other {
    path: PathBuf,
    mtime: Option<std::time::SystemTime>,
    /// (mint, seen_ms, live) of each of its positions.
    held: Vec<(Pubkey, u64, bool)>,
}

fn m8(k: &Pubkey) -> String {
    k.to_string()[..8].to_string()
}

fn sol(l: i128) -> String {
    format!("{:+.4}", l as f64 / 1e9)
}

/// The results in `closed.jsonl` summed (lamports): `(real, paper)`. A line
/// that does not parse is left out; no file is no closed trade yet.
fn closed_totals(path: &std::path::Path) -> Result<(i64, i64), String> {
    #[derive(serde::Deserialize)]
    struct Rec {
        paper: bool,
        net_lamports: i64,
    }
    let bytes = match std::fs::read(path) {
        Ok(b) => b,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok((0, 0)),
        Err(e) => return Err(format!("{}: {e}", path.display())),
    };
    let (mut real, mut paper) = (0i64, 0i64);
    for r in String::from_utf8_lossy(&bytes)
        .lines()
        .filter_map(|l| serde_json::from_str::<Rec>(l).ok())
    {
        let side = if r.paper { &mut paper } else { &mut real };
        *side = side.saturating_add(r.net_lamports);
    }
    Ok((real, paper))
}

impl Engine {
    pub fn new(
        cfg: LongCfg,
        me: Pubkey,
        signer: Option<HotSigner>,
        rpc: Rpc,
        oracle: Oracle,
        out_buy: Option<Out>,
        out_sell: Option<Out>,
    ) -> Result<Self, String> {
        let dir = PathBuf::from(&cfg.state_dir);
        std::fs::create_dir_all(&dir).map_err(|e| format!("{}: {e}", dir.display()))?;
        let book_path = dir.join("positions.json");
        let book = Book::load(&book_path)?;
        let closed_path = dir.join("closed.jsonl");
        // the total stop counts from closed.jsonl: with it on, a file that
        // cannot be read stops the start, as the book's does (off: as before)
        let (total_real, total_paper) = match closed_totals(&closed_path) {
            Ok(t) => t,
            Err(e) if cfg.total_stop_sol > 0.0 => return Err(e),
            Err(_) => (0, 0),
        };
        // float_only: no route from wrapped SOL, only from the floats
        let mut anchors = if cfg.float_only { vec![] } else { vec![c::WSOL_MINT] };
        anchors.extend(cfg.float_pks());
        Ok(Self {
            copy: cfg.copy_pk(),
            cfg,
            me,
            signer,
            rpc,
            bh: Blockhashes::default(),
            oracle,
            out_buy,
            out_sell,
            feed: None,
            book,
            book_path,
            closed_path,
            total_real,
            total_paper,
            anchors,
            slot: 0,
            blockhash: None,
            its_bought: HashMap::new(),
            sol_balance: 0,
            floats: HashMap::new(),
            last_refresh_ms: 0,
            last_hybrid_ms: 0,
            last_save_ms: 0,
            watched: BTreeSet::new(),
            dips: vec![],
            dip_go: None,
            buyback_rr: 0,
            ladder: None,
            others: vec![],
            claim_key: None,
            claims: vec![],
        })
        .map(|mut e: Self| {
            e.others = e
                .cfg
                .other_state_dirs
                .iter()
                .map(|d| Other { path: PathBuf::from(d).join("positions.json"), mtime: None, held: vec![] })
                .collect();
            if !e.others.is_empty() {
                use std::hash::{Hash, Hasher};
                let mut dirs: Vec<&str> = e.cfg.other_state_dirs.iter().map(|d| d.trim_end_matches('/')).collect();
                dirs.push(e.cfg.state_dir.trim_end_matches('/'));
                dirs.sort_unstable();
                dirs.dedup();
                let mut h = std::collections::hash_map::DefaultHasher::new();
                dirs.hash(&mut h);
                e.claim_key = Some(h.finish());
            }
            if e.cfg.ladder.enabled {
                e.ladder = Some(crate::ladder::Ladder::new(e.cfg.ladder.clone()));
            }
            e
        })
    }

    pub fn set_feed(&mut self, f: FeedHandle) {
        self.feed = Some(f);
        self.rewatch();
    }

    /// The blockhash cache a thread keeps fresh (real mode).
    pub fn set_blockhashes(&mut self, bh: Blockhashes) {
        self.bh = bh;
    }

    fn real(&self) -> bool {
        self.cfg.mode == Mode::On
    }

    /// Does another unit on this wallet hold `mint`: seen in the last hour (`live_only`
    /// false, the buy guard), or still open (`live_only` true, the sale's account close)?
    /// Each positions file is reread only when it changed; one that cannot be read
    /// counts as holding nothing (a missing file: that unit has no book yet).
    fn other_holds(&mut self, mint: &Pubkey, now: u64, live_only: bool) -> bool {
        for o in self.others.iter_mut() {
            let mt = std::fs::metadata(&o.path).and_then(|m| m.modified()).ok();
            if mt != o.mtime {
                o.mtime = mt;
                o.held = Book::load(&o.path)
                    .map(|b| b.positions.iter().map(|p| (p.mint_pk(), p.seen_ms, p.live())).collect())
                    .unwrap_or_default();
            }
            if o.held.iter().any(|(m, seen, live)| {
                m == mint && if live_only { *live } else { *live || now.saturating_sub(*seen) < 3_600_000 }
            }) {
                return true;
            }
        }
        false
    }

    /// Claim `mint` for this unit just before its buy is sent (Dec 3: two units copying twin
    /// wallets bought the same coins in the same second; each skips a coin only once the other's
    /// positions file has it, written after the send). `Err` = another unit of this wallet claimed
    /// it first. Off with `join_others` (the units buy the coin together by design) and with no
    /// other units. A claim that cannot be made for any other reason never stops a buy.
    fn claim(&mut self, mint: &Pubkey, now: u64) -> Result<(), String> {
        self.claims.retain(|(_, _, exp)| *exp > now);
        let Some(k) = self.claim_key else { return Ok(()) };
        if self.cfg.join_others || self.claims.iter().any(|(m, _, _)| m == mint) {
            return Ok(());
        }
        #[cfg(target_os = "linux")]
        {
            use std::os::linux::net::SocketAddrExt;
            let name = format!("rugsnipe-long/{k:016x}/{mint}");
            let bound = std::os::unix::net::SocketAddr::from_abstract_name(name.as_bytes())
                .and_then(|a| std::os::unix::net::UnixDatagram::bind_addr(&a));
            match bound {
                Ok(s) => self.claims.push((*mint, s, now + CLAIM_MS)),
                Err(e) if e.kind() == std::io::ErrorKind::AddrInUse => {
                    return Err("coin claimed by another unit on this wallet (the same moment)".into())
                }
                Err(e) => eprintln!("long: claiming {}: {e} (bought without a claim)", m8(mint)),
            }
        }
        #[cfg(not(target_os = "linux"))]
        self.claims.push((*mint, (), now + CLAIM_MS));
        Ok(())
    }

    /// Free a claim whose buy was not sent: another unit may buy the coin.
    fn unclaim(&mut self, mint: &Pubkey) {
        self.claims.retain(|(m, _, _)| m != mint);
    }

    fn killed(&self) -> bool {
        std::path::Path::new(&self.cfg.state_dir)
            .join("KILL")
            .exists()
    }

    /// The result of all the unit's closed trades (lamports), paper or real:
    /// `closed.jsonl`'s total.
    pub fn closed_total(&self, paper: bool) -> i64 {
        if paper {
            self.total_paper
        } else {
            self.total_real
        }
    }

    /// A position just written to `closed.jsonl`: its result joins the total.
    fn count_closed(&mut self, paper: bool, net: i64) {
        let side = if paper { &mut self.total_paper } else { &mut self.total_real };
        *side = side.saturating_add(net);
    }

    /// The total stop (`total_stop_sol`; 0 = off): why no buy is made, once
    /// the result of all the closed trades is at or below `-total_stop_sol`.
    /// Paper and real apart, as the daily stop: paper trades never stop a
    /// live unit.
    fn total_stopped(&self, paper: bool) -> Option<String> {
        let all = self.closed_total(paper);
        (self.cfg.total_stop_sol > 0.0 && (all as f64) <= -self.cfg.total_stop_sol * 1e9)
            .then(|| format!("total stop ({} SOL in all)", sol(all as i128)))
    }

    /// Write the book (pruning is `on_tick`'s, once per tick, so that
    /// positions never move under an index held by the caller).
    fn save(&mut self) {
        if let Err(e) = self.book.save(&self.book_path) {
            eprintln!("long: saving positions: {e}");
        }
        self.last_save_ms = now_ms();
    }

    fn rewatch(&mut self) {
        let want: BTreeSet<Pubkey> = self.book.live().map(|p| p.mint_pk()).chain(self.dips.iter().map(|(d, _)| d.mint)).collect();
        if want != self.watched {
            self.watched = want.clone();
            if let Some(f) = &self.feed {
                f.watch(want);
            }
        }
    }

    /// Run until the feed channel closes.
    pub fn run(&mut self, rx: mpsc::Receiver<FeedMsg>) {
        self.refresh(true);
        self.recover();
        loop {
            match rx.recv_timeout(Duration::from_millis(250)) {
                Ok(FeedMsg::Tx(src, tx)) => self.on_tx(src, &tx),
                Ok(FeedMsg::Slot(s)) => self.on_slot(s),
                Ok(FeedMsg::Up(up)) => println!(
                    "long feed {}",
                    if up { "connected" } else { "disconnected" }
                ),
                Err(mpsc::RecvTimeoutError::Timeout) => {}
                Err(mpsc::RecvTimeoutError::Disconnected) => break,
            }
            self.on_tick(now_ms());
        }
        self.save();
    }

    // ------------------------------------------------------------- inputs
    pub fn on_slot(&mut self, s: u64) {
        self.slot = self.slot.max(s);
    }

    pub fn on_tx(&mut self, src: Src, tx: &TxLite) {
        // the curve of every held coin
        if !tx.err {
            let (me, copy, now) = (self.me, self.copy, now_ms());
            let low = match self.cfg.tp_fast[..] {
                [low, _, _] => low,
                _ => f64::INFINITY,
            };
            for t in tx.trades() {
                for p in self
                    .book
                    .positions
                    .iter_mut()
                    .filter(|p| p.live() && p.mint_pk() == t.mint)
                {
                    // a paper buy (sell) fills on the state at the end of its
                    // landing slot: later trades wait for the fill
                    if p.paper
                        && ((p.state == State::Buying && tx.slot > p.fill_slot())
                            || (p.state == State::Selling && tx.slot > p.sell_land_slot))
                    {
                        continue;
                    }
                    if tx.slot >= p.last_slot {
                        p.vt = t.vt;
                        p.vq = t.vq;
                        p.last_slot = tx.slot;
                        p.peak = p.peak.max(p.price());
                        // the high since our fill, for stall_s
                        if p.state == State::Open && p.price() > p.hi {
                            p.hi = p.price();
                            p.hi_ms = now;
                        }
                        // tp_fast: when the price first reached its low take profit
                        if p.state == State::Open && p.low_ms == 0 && !p.is_dip() && p.price() >= low {
                            p.low_ms = now;
                        }
                    }
                    // the other traders' side, for sell_pressure (ours and
                    // its own left out, as the backtest leaves them out)
                    if p.state == State::Open && t.user != me && t.user != copy {
                        p.flow.push_back((now, !t.is_buy));
                        while p.flow.front().is_some_and(|(m, _)| now.saturating_sub(*m) > 900_000) {
                            p.flow.pop_front();
                        }
                    }
                    if t.complete() {
                        // also while a sell is out: its curve sell fails, and
                        // the next one goes to the pool
                        p.graduated = true;
                        if p.state == State::Open && p.reason.is_none() {
                            p.reason = Some(Reason::Complete);
                        }
                    }
                }
            }
            if !self.dips.is_empty() {
                let ts: Vec<(Pubkey, u64, u64)> = tx.trades().iter().map(|t| (t.mint, t.vt, t.vq)).collect();
                self.on_dip_trades(tx.slot, &ts);
            }
        }
        if src == Src::Ours || tx.signer() == Some(self.me) {
            self.on_ours(tx);
        }
        // the ladder flip: a unit of its own (the copied wallet's buys are
        // not copied there)
        if let Some(d) = self.ladder.as_mut() {
            let hits = d.on_tx(tx);
            for h in hits {
                self.on_ladder(h);
            }
            return;
        }
        // its transactions: those it paid for, and those a trading service signed first and paid for, its own
        // signature inside (Dec 4: detect::read keeps only the trades whose event names it)
        if !tx.err && (tx.signer() == Some(self.copy) || tx.keys.contains(&self.copy)) {
            let o = self.oracle.clone();
            for s in detect::read(tx, &self.copy, &|m: &Pubkey| o.lamports_per_unit(m)) {
                match s {
                    Seen::Buy(t) => self.on_trigger(*t),
                    Seen::Sell { mint, .. } => {
                        // it sold before any rule of ours fired: out behind it,
                        // as the backtest sells (its price path ends at its sale)
                        let follow = self.cfg.follow_its_sell;
                        let (early_s, early_below) =
                            (self.cfg.follow_early_s.clone(), self.cfg.follow_early_below);
                        let fees = self.paper_fees();
                        let now = now_ms();
                        for p in self
                            .book
                            .positions
                            .iter_mut()
                            .filter(|p| p.mint_pk() == mint && !p.is_dip())   // the dip leg never follows its sale
                        {
                            // an early sale of a coin that has not taken off:
                            // followed even when its sales are not
                            // (follow_early_s; the age is from when we saw its buy)
                            let age_s = now.saturating_sub(p.seen_ms) / 1000;
                            let early = early_s.len() == 2
                                && (early_s[0]..early_s[1]).contains(&age_s)
                                && p.price() < early_below;
                            if early && !follow && p.live() {
                                println!(
                                    "long its-sell #{} {} early ({age_s} s after its buy, at {:.2}x): following it",
                                    p.id,
                                    m8(&mint),
                                    p.price()
                                );
                            }
                            if !follow && !early {
                                // our own exits stay, on every sale of it (a
                                // second sale event, or the same one delivered
                                // twice, must not take us out: 2026-11-12);
                                // what selling behind its first would have
                                // made goes on the record
                                if !p.live() || p.its_sell_px != 0.0 {
                                    continue;
                                }
                                p.its_sell_px = p.price();
                                p.its_sell_net = if p.state == State::Buying {
                                    0
                                } else {
                                    Self::paper_net(p, fees)
                                };
                                println!(
                                    "long its-sell #{} {} at {:.2}x: not followed (would make {} SOL); holding to our exits",
                                    p.id,
                                    m8(&mint),
                                    p.its_sell_px,
                                    sol(p.its_sell_net as i128)
                                );
                                continue;
                            }
                            // (an exit of ours waiting to be retried goes now too)
                            if p.state == State::Open && p.reason != Some(Reason::Complete) {
                                p.reason = Some(Reason::ItsSell);
                                println!("long its-sell #{} {}: out behind it", p.id, m8(&mint));
                            } else if p.live() {
                                // our buy still out, or a sell of ours: out
                                // behind it as soon as the buy fills
                                p.its_sold = true;
                                println!(
                                    "long its-sell #{} {} while {:?}: out behind it once filled",
                                    p.id,
                                    m8(&mint),
                                    p.state
                                );
                            }
                        }
                    }
                    Seen::SolBuy { t, .. } => {
                        if self.cfg.copy_sol_coins {
                            self.on_trigger(*t);
                        }
                    }
                }
            }
        }
    }

    /// The dip entry: trades (mint, vt, vq after it) of a slot. A watched coin traded in a later slot than its buy, at
    /// or under (1 - dip_drop) of the price its buy left, is bought (at most once a coin); the buy's reference becomes
    /// that state.
    pub fn on_dip_trades(&mut self, slot: u64, trades: &[(Pubkey, u64, u64)]) {
        let lim = 1.0 - self.cfg.dip_drop;
        let mut fired = vec![];
        for &(mint, vt, vq) in trades {
            if let Some(i) = self.dips.iter().position(|(d, _)| {
                d.mint == mint && slot > d.slot && d.vt_post > 0 && vt > 0
                    && (vq as f64 / vt as f64) <= lim * (d.vq_post as f64 / d.vt_post as f64)
            }) {
                let (mut d, _) = self.dips.remove(i);
                println!(
                    "long dip {} at {:.2}x its price, slot +{}: buying",
                    m8(&d.mint),
                    (vq as f64 / vt as f64) / (d.vq_post as f64 / d.vt_post as f64),
                    slot - d.slot
                );
                d.vt_post = vt;
                d.vq_post = vq;
                d.slot = slot;
                fired.push(d);
            }
        }
        for d in fired {
            self.dip_go = Some(d.mint);
            self.on_trigger(d);
        }
        self.rewatch();
    }

    fn skip(&self, t: &Trigger, why: &str) {
        println!(
            "long skip {} its {} SOL ({}): {why}",
            m8(&t.mint),
            t.sol_value
                .map_or("?".into(), |v| format!("{:.3}", v as f64 / 1e9)),
            if t.route.is_some() {
                "multihop"
            } else {
                "direct"
            }
        );
    }

    pub fn on_trigger(&mut self, t: Trigger) {
        let now = now_ms();
        let t0 = std::time::Instant::now();
        // its own trade prices a token it paid with when the SOL came in the
        // same transaction (a Jupiter leg): a WBTC/SOL rate on every such buy
        if let Some(v) = t.sol_value {
            if t.via_jupiter && t.input_amount > 0 && !c::is_sol_like_quote_mint(&t.input_mint) {
                self.oracle
                    .set(t.input_mint, v as f64 / t.input_amount as f64);
            }
        }
        // a dip that fired buys now: its buy was seen (and guarded) when the watch began
        let dip_go = self.dip_go.take() == Some(t.mint);
        let rebuy = !dip_go
            && self
                .its_bought
                .insert(t.mint, now)
                .is_some_and(|at| now.saturating_sub(at) < 3_600_000);
        if !t.sol_coin && !self.cfg.copy_token_coins {
            // a unit of its SOL-priced coins only (copy_token_coins = false): its token coins are not copied
            return;
        }
        let Some(v) = t.sol_value else {
            // Nov 29: priced from the next refresh on (6LwMLkCe's unit skipped 23 such buys in 6 days, for 5 bought)
            let learned = if self.oracle.want(t.input_mint) { "; its price is asked for from now on" } else { "" };
            return self.skip(&t, &format!("its buy has no SOL value (paid in {}, unpriced){learned}", m8(&t.input_mint)));
        };
        if (v as f64) < self.cfg.min_sol * 1e9 {
            // its smaller tiers: not copied, not journaled
            return;
        }
        if self.cfg.min_fee_bps > 0 && t.fee_bps > 0 && t.fee_bps < self.cfg.min_fee_bps {
            return self.skip(
                &t,
                &format!("fee tier {} bps under min_fee_bps {}", t.fee_bps, self.cfg.min_fee_bps),
            );
        }
        if rebuy {
            return self.skip(&t, "its second buy of the coin");
        }
        // the dip leg may join the copy leg on its coin (one of each); the copy never doubles
        if self
            .book
            .positions
            .iter()
            .any(|p| p.mint_pk() == t.mint && now.saturating_sub(p.seen_ms) < 3_600_000 && (!dip_go || p.is_dip()))
        {
            return self.skip(&t, if dip_go { "coin already ours (its dip leg)" } else { "coin already ours" });
        }
        if !self.others.is_empty() && self.other_holds(&t.mint, now, false) {
            if !self.cfg.join_others {
                return self.skip(&t, "coin held by the other unit on this wallet");
            }
            // join_others: two of our wallets agree on the coin; both units hold it, the account stays open for either
            println!("long join {} its {} SOL: held by another unit on this wallet, bought too (join_others)",
                m8(&t.mint), t.sol_value.map_or("?".into(), |v| format!("{:.3}", v as f64 / 1e9)));
        }
        if t.real_token_post == Some(0) {
            return self.skip(&t, "curve complete");
        }
        if self.cfg.mode == Mode::Off {
            return self.skip(&t, "mode off");
        }
        if self.killed() {
            return self.skip(&t, "KILL file");
        }
        let paper = !self.real();
        let today = self.book.realized_today(now, paper);
        if (today as f64) <= -self.cfg.daily_stop_sol * 1e9 {
            return self.skip(
                &t,
                &format!("daily stop ({} SOL today)", sol(today as i128)),
            );
        }
        if let Some(why) = self.total_stopped(paper) {
            return self.skip(&t, &why);
        }
        // a SOL-priced coin (copy_sol_coins): SOL on its curve, as the ladder buys
        let plan = if t.sol_coin {
            match pump_codec::multihop::Route::new(
                c::WSOL_MINT,
                vec![pump_codec::multihop::Hop::curve(&t.mint, &t.coin_program, &c::WSOL_MINT, &c::SPL_TOKEN_PROGRAM_ID)],
            ) {
                Ok(r) => route::Plan { route: r, anchor: c::WSOL_MINT, anchor_program: c::SPL_TOKEN_PROGRAM_ID, how: "sol curve" },
                Err(e) => return self.skip(&t, &format!("route: {e:?}")),
            }
        } else {
            match route::plan(&t, &self.anchors, &mut self.rpc) {
                Ok(p) => p,
                Err(e) => return self.skip(&t, &format!("route: {e}")),
            }
        };
        // the dip leg pays with a float only (dip_float_only, Nov 19: m15f, wSOL-paid dips +3.1% and negative its last
        // 2 weeks, float-paid +15.9%)
        let dip_pays = !self.cfg.dip_float_only || plan.anchor != c::WSOL_MINT;
        if dip_go && !dip_pays {
            return self.skip(&t, "the dip leg pays with a float only");
        }
        // the dip entry: watch the coin instead of buying behind it (every guard above passed and runs again on the dip)
        if self.cfg.dip_drop > 0.0 && !dip_go {
            if !dip_pays && self.cfg.dip_stake_sol <= 0.0 {
                return self.skip(&t, "the dip leg pays with a float only");
            }
            if dip_pays && !self.dips.iter().any(|(d, _)| d.mint == t.mint) {
                println!(
                    "long dip-watch {} its {:.3} SOL: buys at or under {:.2}x its price within {} s",
                    m8(&t.mint),
                    v as f64 / 1e9,
                    1.0 - self.cfg.dip_drop,
                    self.cfg.dip_within_s
                );
                self.dips.push((t.clone(), now + self.cfg.dip_within_s * 1000));
                self.rewatch();
            }
            // the dip unit: no copy at once; the split (dip_stake_sol > 0): the copy buys now as well
            if self.cfg.dip_stake_sol <= 0.0 {
                return;
            }
        }
        // each leg has its own max_open: the dip leg never takes the copy's room (checked after the watch is parked, so a full copy leg
        // does not cost the coin its dip watch)
        let open = self.book.live().filter(|p| p.paper == paper && p.is_dip() == dip_go).count();
        if open >= self.cfg.max_open {
            return self.skip(&t, &format!("{open} open (max_open)"));
        }
        let stake = if dip_go && self.cfg.dip_stake_sol > 0.0 {
            (self.cfg.dip_stake_sol * 1e9) as u64
        } else {
            self.cfg.stake_for(plan.anchor != c::WSOL_MINT)
        };
        // our amount in, in anchor units, and its SOL value
        let amount_in = if plan.anchor == c::WSOL_MINT {
            stake
        } else {
            match self.oracle.lamports_per_unit(&plan.anchor) {
                Some(p) if p > 0.0 => (stake as f64 / p) as u64,
                _ => return self.skip(&t, &format!("no price for the float {}", m8(&plan.anchor))),
            }
        };
        // a float under the stake (a loss is paid back in it) buys with what
        // it holds, down to `float_min_frac` of the stake
        let (stake, amount_in) = if !paper && plan.anchor != c::WSOL_MINT {
            let held = self.floats.get(&plan.anchor).copied().unwrap_or(0);
            match self.cfg.float_buy(stake, amount_in, held) {
                Some(x) => x,
                None => return self.skip(&t, &format!("float {} under the stake", m8(&plan.anchor))),
            }
        } else {
            (stake, amount_in)
        };
        // our share of its buy: in the same unit when we pay what it paid
        let share = if plan.anchor == t.input_mint && t.input_amount > 0 {
            amount_in as f64 / t.input_amount as f64
        } else {
            stake as f64 / v as f64
        };
        let quote_in_est = (t.its_quote_in as f64 * share) as u64;
        let min_out = pos::buy_min_out(t.vt_post, t.vq_post, quote_in_est, self.cfg.max_premium);
        let (input, hops) = Position::store_route(&plan.route);
        let id = self.book.next_id;
        self.book.next_id += 1;
        let mut p = Position {
            id,
            paper,
            mint: t.mint.to_string(),
            quote_mint: t.quote_mint.to_string(),
            quote_program: t.quote_program.to_string(),
            coin_program: t.coin_program.to_string(),
            anchor: plan.anchor.to_string(),
            anchor_program: plan.anchor_program.to_string(),
            route_input: input,
            route: hops,
            how: plan.how.to_string(),
            its_sig: t.sig.clone(),
            its_slot: t.slot,
            its_lamports: v,
            its_quote_in: t.its_quote_in,
            its_tokens: t.its_tokens,
            seen_ms: now,
            vt_ref: t.vt_post,
            vq_ref: t.vq_post,
            amount_in,
            stake_lamports: stake,
            tokens: 0,
            state: State::Buying,
            buy_sig: None,
            buy_sent_ms: now,
            sell_sigs: vec![],
            sell_sent_ms: 0,
            sell_tries: 0,
            reason: None,
            vt: t.vt_post,
            vq: t.vq_post,
            last_slot: t.slot,
            peak: 1.0,
            out_anchor: 0,
            out_lamports: 0,
            net_lamports: 0,
            closed_ms: 0,
            costs: 0,
            quote_in: quote_in_est,
            sell_next_ms: 0,
            dropped: false,
            graduated: false,
            // the slot we saw its buy in (our feed's latest), plus the landing
            land_slot: t.slot.max(self.slot) + self.cfg.paper_land_slots,
            applied: vec![],
            send_fails: 0,
            its_sold: false,
            fee_bps: t.fee_bps,
            sell_land_slot: 0,
            its_sell_px: 0.0,
            its_sell_net: 0,
            next_chase_ms: 0,
            recovered: false,
            entry_px: 0.0,
            hi: 0.0,
            hi_ms: 0,
            low_ms: 0,
            flow: Default::default(),
            sol_curve: t.sol_coin,
            leg: if dip_go { "dip".into() } else { String::new() },
        };
        if let Err(why) = self.claim(&t.mint, now) {
            return self.skip(&t, &why);
        }
        if paper {
            println!(
                "long paper-buy #{id}{} {} its {:.3} SOL route {} ({} hops) stake {:.3} SOL; seen at its slot +{}, fills at the end of +{}; fee {} bps",
                if dip_go { " (dip)" } else { "" },
                m8(&t.mint),
                v as f64 / 1e9,
                plan.how,
                plan.route.hops.len(),
                stake as f64 / 1e9,
                self.slot.saturating_sub(t.slot),
                p.land_slot - t.slot,
                t.fee_bps
            );
        } else {
            // money checks
            let reserve = (self.cfg.reserve_sol * 1e9) as u64;
            if plan.anchor == c::WSOL_MINT {
                if self.sol_balance < stake + reserve {
                    self.unclaim(&t.mint);
                    return self.skip(
                        &t,
                        &format!(
                            "SOL balance {:.3} under the stake + reserve {:.3}",
                            self.sol_balance as f64 / 1e9,
                            reserve as f64 / 1e9
                        ),
                    );
                }
            } else if self.floats.get(&plan.anchor).copied().unwrap_or(0) < amount_in {
                self.unclaim(&t.mint);
                return self.skip(&t, &format!("float {} under the stake", m8(&plan.anchor)));
            }
            match self.send_buy(&p, &plan.route, min_out) {
                Ok(sig) => {
                    println!(
                        "long buy #{id}{} {} its {:.3} SOL route {} ({} hops) in {} of {} min_out {} sent {} in {} ms; seen at its slot +{}; fee {} bps",
                        if dip_go { " (dip)" } else { "" },
                        m8(&t.mint),
                        v as f64 / 1e9,
                        plan.how,
                        plan.route.hops.len(),
                        amount_in,
                        m8(&plan.anchor),
                        min_out,
                        &sig[..8],
                        t0.elapsed().as_millis(),
                        self.slot.saturating_sub(t.slot),
                        t.fee_bps
                    );
                    p.buy_sig = Some(sig);
                    if plan.anchor == c::WSOL_MINT {
                        self.sol_balance = self.sol_balance.saturating_sub(stake);
                    } else if let Some(f) = self.floats.get_mut(&plan.anchor) {
                        *f = f.saturating_sub(amount_in);
                    }
                }
                Err(e) => {
                    self.unclaim(&t.mint);
                    return self.skip(&t, &format!("send: {e}"));
                }
            }
        }
        self.book.positions.push(p);
        self.rewatch();
        self.save();
    }

    /// The ladder flip's buy (`ladder.rs`, 2026-11-18): `stake_sol` on the
    /// SOL-priced curve at once, whoever the ladder's wallets are. The same
    /// guards as a copy (mode, KILL, the coin already ours, `max_open`, the
    /// daily stop, the balance); the exits are the configured ones (the flip:
    /// `tp_from_fill` with `take_profit` 1.2 and `max_hold_s` 30, from now).
    fn on_ladder(&mut self, h: crate::ladder::Hit) {
        let now = now_ms();
        let t0 = std::time::Instant::now();
        let tag = format!("ladder {} slot {} wallets {}", m8(&h.mint), h.slot, h.wallets.len());
        let skip = |why: &str| println!("long skip {tag}: {why}");
        if self.cfg.mode == Mode::Off {
            return skip("mode off");
        }
        if self.killed() {
            return skip("KILL file");
        }
        if self.book.positions.iter().any(|p| p.live() && p.mint_pk() == h.mint) {
            return skip("coin already ours");
        }
        let paper = !self.real();
        let open = self.book.live().filter(|p| p.paper == paper).count();
        if open >= self.cfg.max_open {
            return skip(&format!("{open} open (max_open)"));
        }
        let today = self.book.realized_today(now, paper);
        if (today as f64) <= -self.cfg.daily_stop_sol * 1e9 {
            return skip(&format!("daily stop ({} SOL today)", sol(today as i128)));
        }
        if let Some(why) = self.total_stopped(paper) {
            return skip(&why);
        }
        let stake = self.cfg.stake_for(false);
        // the curve's SOL our buy moves (its fee off the input), and the
        // fewest tokens it may return: the state after the ladder, up to
        // `max_premium` higher
        let quote_in_est = stake * 10_000 / (10_000 + CURVE_FEE_BPS as u64);
        let min_out = pos::buy_min_out(h.vt, h.vq, quote_in_est, self.cfg.max_premium);
        let route = match pump_codec::multihop::Route::new(
            c::WSOL_MINT,
            vec![pump_codec::multihop::Hop::curve(&h.mint, &h.token_program, &c::WSOL_MINT, &c::SPL_TOKEN_PROGRAM_ID)],
        ) {
            Ok(r) => r,
            Err(e) => return skip(&format!("route: {e:?}")),
        };
        let (input, hops) = Position::store_route(&route);
        let id = self.book.next_id;
        let mut p = Position {
            id,
            paper,
            mint: h.mint.to_string(),
            quote_mint: c::WSOL_MINT.to_string(),
            quote_program: c::SPL_TOKEN_PROGRAM_ID.to_string(),
            coin_program: h.token_program.to_string(),
            anchor: c::WSOL_MINT.to_string(),
            anchor_program: c::SPL_TOKEN_PROGRAM_ID.to_string(),
            route_input: input,
            route: hops,
            how: "ladder".to_string(),
            its_sig: String::new(),
            its_slot: h.slot,
            its_lamports: stake,
            its_quote_in: quote_in_est,
            its_tokens: 0,
            seen_ms: now,
            vt_ref: h.vt,
            vq_ref: h.vq,
            amount_in: stake,
            stake_lamports: stake,
            tokens: 0,
            state: State::Buying,
            buy_sig: None,
            buy_sent_ms: now,
            sell_sigs: vec![],
            sell_sent_ms: 0,
            sell_tries: 0,
            reason: None,
            vt: h.vt,
            vq: h.vq,
            last_slot: h.slot,
            peak: 1.0,
            out_anchor: 0,
            out_lamports: 0,
            net_lamports: 0,
            closed_ms: 0,
            costs: 0,
            quote_in: quote_in_est,
            sell_next_ms: 0,
            dropped: false,
            graduated: false,
            land_slot: h.slot.max(self.slot) + self.cfg.paper_land_slots,
            applied: vec![],
            send_fails: 0,
            its_sold: false,
            fee_bps: CURVE_FEE_BPS,
            sell_land_slot: 0,
            its_sell_px: 0.0,
            its_sell_net: 0,
            next_chase_ms: 0,
            recovered: false,
            entry_px: 0.0,
            hi: 0.0,
            hi_ms: 0,
            low_ms: 0,
            flow: Default::default(),
            sol_curve: true,
            leg: String::new(),
        };
        if paper {
            println!(
                "long paper-buy #{id} {tag} stake {:.3} SOL; seen at the ladder's slot +{}, fills at the end of +{}",
                stake as f64 / 1e9,
                self.slot.saturating_sub(h.slot),
                p.land_slot - h.slot
            );
        } else {
            let reserve = (self.cfg.reserve_sol * 1e9) as u64;
            if self.sol_balance < stake + reserve {
                return skip(&format!(
                    "SOL balance {:.3} under the stake + reserve {:.3}",
                    self.sol_balance as f64 / 1e9,
                    reserve as f64 / 1e9
                ));
            }
            match self.send_buy(&p, &route, min_out) {
                Ok(sig) => {
                    println!(
                        "long buy #{id} {tag} in {stake} lamports min_out {min_out} sent {} in {} ms; seen at the ladder's slot +{}",
                        &sig[..8.min(sig.len())],
                        t0.elapsed().as_millis(),
                        self.slot.saturating_sub(h.slot)
                    );
                    p.buy_sig = Some(sig);
                    self.sol_balance = self.sol_balance.saturating_sub(stake);
                }
                Err(e) => return skip(&format!("send: {e}")),
            }
        }
        self.book.next_id += 1;
        self.book.positions.push(p);
        self.rewatch();
        self.save();
    }

    /// A buy's tips: one sender, its tip; several, one transaction for all
    /// (the first named sender gets `buy_tip_lamports`, the others their
    /// own minimum), and the primary's index.
    fn buy_tips(&self) -> (usize, Vec<Option<(Pubkey, u64)>>) {
        match &self.out_buy {
            None => (0, vec![]),
            Some(o) if o.labels().len() <= 1 => (0, o.tips(self.cfg.buy_tip_lamports)),
            Some(o) => o.tips_one_tx(
                self.cfg.buy_tip_lamports,
                self.cfg.buy_senders.first().map(String::as_str).unwrap_or(""),
            ),
        }
    }

    fn fees(&self, buy: bool) -> (Fees, Vec<Option<(Pubkey, u64)>>) {
        let tip = if buy {
            self.cfg.buy_tip_lamports
        } else {
            self.cfg.sell_tip_lamports
        };
        let out = if buy { &self.out_buy } else { &self.out_sell };
        let tips = if buy {
            self.buy_tips().1
        } else {
            out.as_ref().map(|o| o.tips(tip)).unwrap_or_default()
        };
        (
            Fees {
                cu_limit: self.cfg.cu_limit,
                cu_price: if buy {
                    self.cfg.buy_cu_price
                } else {
                    self.cfg.sell_cu_price
                },
                tip: None,
            },
            tips,
        )
    }

    /// The cache's hash (a thread keeps it fresh), else one from this
    /// process's last fetch, else a fetch now.
    fn blockhash(&mut self) -> Result<[u8; 32], String> {
        if let Some(h) = self.bh.get(BLOCKHASH_MAX_AGE_MS) {
            return Ok(h);
        }
        match self.blockhash {
            Some((h, at)) if now_ms().saturating_sub(at) < BLOCKHASH_MAX_AGE_MS => Ok(h),
            _ => {
                let (h, _) = self.rpc.blockhash()?;
                self.blockhash = Some((h, now_ms()));
                self.bh.set(h);
                Ok(h)
            }
        }
    }

    /// Sign one copy per sender (each with its tip), send them, and the
    /// first copy through `sendTransaction` too. Returns every signature
    /// (first: the one `sendTransaction` carried).
    fn send_signed(
        &mut self,
        kind: VariantKind,
        ixs_for: &dyn Fn(Option<(Pubkey, u64)>) -> Vec<pump_codec::Instruction>,
    ) -> Result<Vec<String>, String> {
        let bh = self.blockhash()?;
        let signer = self.signer.as_ref().ok_or("no wallet loaded")?;
        let (_, tips) = self.fees(kind == VariantKind::Buy);
        let tips = if tips.is_empty() { vec![None] } else { tips };
        let mut txs = vec![];
        if kind == VariantKind::Buy && tips.len() > 1 {
            // a buy through several senders: ONE transaction with every
            // sender's tip, the same bytes to each (one signature: it
            // cannot buy twice)
            let (p, _) = self.buy_tips();
            let extra: Vec<(Pubkey, u64)> = tips
                .iter()
                .enumerate()
                .filter(|(i, _)| *i != p)
                .filter_map(|(_, t)| *t)
                .collect();
            let tx = match txb::sign(&self.me, &txb::with_tips(&self.me, ixs_for(tips[p]), &extra), &bh, |m| {
                signer.sign(m)
            }) {
                Ok(tx) => tx,
                Err(e) => {
                    // too long with the extra tips (a 3-hop route): the
                    // primary sender's tip alone
                    eprintln!("long send: one-transaction buy ({e}), the primary sender's tip only");
                    txb::sign(&self.me, &ixs_for(tips[p]), &bh, |m| signer.sign(m)).map_err(|e| e.to_string())?
                }
            };
            txs = vec![tx; tips.len()];
        } else {
            for tip in &tips {
                let ixs = ixs_for(*tip);
                txs.push(
                    txb::sign(&self.me, &ixs, &bh, |m| signer.sign(m)).map_err(|e| e.to_string())?,
                );
            }
        }
        let first = bs58::encode(txs[0].1).into_string();
        let out = if kind == VariantKind::Buy {
            &self.out_buy
        } else {
            &self.out_sell
        };
        // the senders and the RPC copy at the same time (the RPC copy is
        // the same bytes as the first sender's: the same signature)
        let rpc = &self.rpc;
        let rpc_copy = (self.cfg.rpc_send || out.is_none()).then_some(&txs[0].0);
        let (sent, rpc_res) = std::thread::scope(|sc| {
            let h = rpc_copy.map(|b| sc.spawn(move || rpc.send(b)));
            let sent = out
                .as_ref()
                .map(|o| o.send_each(kind, &txs, &tips))
                .unwrap_or_default();
            (
                sent,
                h.map(|h| h.join().unwrap_or_else(|_| Err("rpc send thread".into()))),
            )
        });
        let mut accepted = false;
        for s in &sent {
            accepted |= s.ok;
            if !s.ok {
                eprintln!("long send {} {}: {}", s.label, &s.sig[..8], s.why);
            }
        }
        match rpc_res {
            Some(Ok(_)) => accepted = true,
            Some(Err(e)) => eprintln!("long send rpc {}: {e}", &first[..8]),
            None => {}
        }
        if !accepted {
            return Err("no path accepted the transaction".into());
        }
        let mut sigs: Vec<String> = txs
            .iter()
            .map(|(_, s)| bs58::encode(s).into_string())
            .collect();
        sigs.dedup();
        Ok(sigs)
    }

    fn send_buy(
        &mut self,
        p: &Position,
        r: &pump_codec::multihop::Route,
        min_out: u64,
    ) -> Result<String, String> {
        let (fees, _) = self.fees(true);
        let (ap, cp) = (
            Position::pk(&p.anchor_program),
            Position::pk(&p.coin_program),
        );
        let (me, amount_in) = (self.me, p.amount_in);
        self.buyback_rr = self.buyback_rr.wrapping_add(1);
        let bb = self.buyback_rr;
        let r = r.clone();
        if p.sol_curve {
            let mint = p.mint_pk();
            return self
                .send_signed(VariantKind::Buy, &move |tip| {
                    txb::sol_buy_ixs(&me, &mint, &cp, amount_in, min_out, &Fees { tip, ..fees })
                })
                .map(|v| v.into_iter().next().unwrap_or_default());
        }
        // one buy sender: one transaction (two landing would double the position)
        self.send_signed(VariantKind::Buy, &move |tip| {
            txb::buy_ixs(
                &me,
                &r,
                &ap,
                &cp,
                amount_in,
                min_out,
                &Fees { tip, ..fees },
                bb,
            )
        })
        .map(|v| v.into_iter().next().unwrap_or_default())
    }

    /// Expected anchor out for selling our tokens now, and the floor. The
    /// floor drops only after sells that landed and failed (`sell_tries`:
    /// the price moved past the floor), never after send errors or drops
    /// (`send_fails`): 2 landed failures take half, 4 take almost any
    /// price (a coin that cannot be sold is a full loss, 2RR6sfbi).
    fn sell_min_out(&self, p: &Position) -> u64 {
        let quote_out = pos::curve_sell_live(p.vt, p.vq, p.tokens, p.fee(CURVE_FEE_BPS)) as f64;
        // the route's other hops at our buy's own rate (anchor per quote)
        let rate = if p.quote_in > 0 && p.anchor != p.quote_mint {
            p.amount_in as f64 / p.quote_in as f64
        } else {
            1.0
        };
        let expected = quote_out * rate;
        let slack = match (p.reason, p.sell_tries) {
            (_, n) if n >= 4 => 0.9,
            (_, n) if n >= 2 => 0.5,
            (Some(Reason::Tp), _) => self.cfg.sell_slack_tp,
            _ => self.cfg.sell_slack_exit,
        };
        (expected * (1.0 - slack)) as u64
    }

    fn send_sell(&mut self, i: usize) -> Result<Vec<String>, String> {
        let p = self.book.positions[i].clone();
        let mut r = p.buy_route().ok_or("stored route unreadable")?.reversed();
        // the curve completed (or sells keep failing on it): the coin trades
        // on its canonical PumpSwap pool now
        let coin = p.mint_pk();
        let pool = pump_codec::pda::canonical_pump_swap_pool(&coin, &Position::pk(&p.quote_mint));
        if p.reason == Some(Reason::Complete)
            || p.graduated
            || (p.sell_tries >= 3 && route::Chain::pool_exists(&mut self.rpc, &pool))
        {
            let qp = if p.quote_program.is_empty() {
                c::TOKEN_2022_PROGRAM_ID
            } else {
                Position::pk(&p.quote_program)
            };
            let hops: Vec<_> = r
                .hops
                .iter()
                .map(|h| {
                    if h.venue == pump_codec::multihop::Venue::Curve && h.base_mint == coin {
                        pump_codec::multihop::Hop::pool(
                            &pool,
                            &coin,
                            &Position::pk(&p.coin_program),
                            &h.quote_mint,
                            &qp,
                        )
                    } else {
                        *h
                    }
                })
                .collect();
            r = pump_codec::multihop::Route::new(r.input, hops).map_err(|e| format!("{e:?}"))?;
        }
        // the coin's account stays open while another unit, or our other leg on the coin, still holds it
        let sibling = self.book.positions.iter().enumerate().any(|(j, q)| j != i && q.live() && q.mint == p.mint);
        let other = sibling || (!self.others.is_empty() && self.other_holds(&p.mint_pk(), now_ms(), true));
        let close_coin = pos::close_on_sale(p.sell_tries, other);
        let min_out = self.sell_min_out(&p);
        let (fees, _) = self.fees(false);
        let on_curve = r.hops.iter().all(|h| h.venue == pump_codec::multihop::Venue::Curve);
        if p.sol_curve && on_curve {
            let (mint, cp, me, tokens) = (p.mint_pk(), Position::pk(&p.coin_program), self.me, p.tokens);
            return self.send_signed(VariantKind::Sell, &move |tip| {
                txb::sol_sell_ixs(&me, &mint, &cp, tokens, min_out, &Fees { tip, ..fees }, close_coin)
            });
        }
        let (ap, cp, me, tokens) = (
            Position::pk(&p.anchor_program),
            Position::pk(&p.coin_program),
            self.me,
            p.tokens,
        );
        self.buyback_rr = self.buyback_rr.wrapping_add(1);
        let bb = self.buyback_rr;
        self.send_signed(VariantKind::Sell, &move |tip| {
            txb::sell_ixs(
                &me,
                &r,
                &ap,
                &cp,
                tokens,
                min_out,
                close_coin,
                &Fees { tip, ..fees },
                bb,
            )
        })
    }

    /// Our own transaction: a fill, a sell, or a failure of either. Booked
    /// once, whichever way it arrives (the feed, a chain check, both).
    fn on_ours(&mut self, tx: &TxLite) {
        let sig = tx.sig_b58();
        let me = self.me;
        let Some(i) =
            self.book.positions.iter().position(|p| {
                p.buy_sig.as_deref() == Some(sig.as_str()) || p.sell_sigs.contains(&sig)
            })
        else {
            return;
        };
        if !self.book.positions[i].apply(&sig) {
            return;
        }
        let now = now_ms();
        let price = {
            let a = Position::pk(&self.book.positions[i].anchor);
            if a == c::WSOL_MINT {
                Some(1.0)
            } else {
                self.oracle.last_known(&a)
            }
        };
        let p = &mut self.book.positions[i];
        let anchor = Position::pk(&p.anchor);
        let mint = p.mint_pk();
        // chain-true running result: lamports plus a float's token change
        let lam = tx.lamport_delta(&me);
        let anc = if anchor == c::WSOL_MINT {
            0
        } else {
            tx.token_delta(&me, &anchor)
        };
        if anc != 0 && price.is_none() {
            println!(
                "long WARNING #{} {}: no price for the float {}; its {} units are booked at 0",
                p.id,
                m8(&mint),
                m8(&anchor),
                anc
            );
        }
        p.net_lamports += lam as i64 + (anc as f64 * price.unwrap_or(0.0)) as i64;
        let is_buy = p.buy_sig.as_deref() == Some(sig.as_str());
        if tx.err {
            p.costs += tx.fee;
            if is_buy {
                p.state = State::Failed;
                p.dropped = false;
                p.closed_ms = now;
                // (2026-12-05: where the refused buy landed, against its buy's slot: the
                // measure of a second sender, since a buy a slot late is the one refused)
                println!(
                    "long buy-failed #{} {} cost {} landed at its slot +{}",
                    p.id,
                    m8(&mint),
                    sol(lam),
                    tx.slot.saturating_sub(p.its_slot)
                );
            } else if p.state == State::Selling {
                p.state = State::Open;
                p.sell_tries += 1;
                let cap = (self.cfg.max_sell_fail_sol * 1e9) as u64;
                let wait = pos::sell_backoff_ms(p.sell_tries, p.costs, cap);
                p.sell_next_ms = now + wait;
                println!(
                    "long sell-failed #{} {} try {} cost {} (next try in {} s)",
                    p.id,
                    m8(&mint),
                    p.sell_tries,
                    sol(lam),
                    wait / 1000
                );
                if cap > 0 && p.costs >= cap && p.costs - tx.fee < cap {
                    println!(
                        "long CRITICAL sells of #{} {} keep failing: {} tries, {} SOL of failed fees; retrying every 10 min",
                        p.id,
                        m8(&mint),
                        p.sell_tries,
                        sol(-(p.costs as i128))
                    );
                }
                // the curve may have completed unseen (a feed gap, a
                // restart): read it, so the next sell goes to the pool
                let (id, graduated) = (p.id, p.graduated);
                if !graduated && self.rpc.curve_complete(&mint) == Some(true) {
                    let p = &mut self.book.positions[i];
                    p.graduated = true;
                    println!(
                        "long #{id} {}: the curve is complete; selling on the pool",
                        m8(&mint)
                    );
                }
            }
        } else if is_buy && (p.state == State::Buying || (p.state == State::Failed && p.dropped)) {
            if p.dropped {
                println!(
                    "long late-fill #{} {}: the buy given up landed after all",
                    p.id,
                    m8(&mint)
                );
                p.dropped = false;
                p.closed_ms = 0;
            }
            p.tokens = tx.token_delta(&me, &mint).max(0) as u64;
            // our curve trade's quote in (the rate for the sell bound); the
            // trigger's estimate stays when the trade is not in the transaction
            match tx
                .trades()
                .iter()
                .find(|t| t.user == me && t.mint == mint && t.is_buy)
            {
                Some(t) => p.quote_in = t.quote_amount,
                None => println!(
                    "long WARNING #{} {}: no curve trade of ours in the fill; keeping the estimated quote",
                    p.id,
                    m8(&mint)
                ),
            }
            p.state = if p.tokens > 0 {
                State::Open
            } else {
                State::Failed
            };
            for t in tx.trades().iter().filter(|t| t.mint == mint) {
                p.vt = t.vt;
                p.vq = t.vq;
                p.last_slot = tx.slot;
            }
            // what happened while the buy was out decides the exit now:
            // the curve completed (sell on the pool), or it sold (out
            // behind it)
            if p.state == State::Open {
                p.entry_px = p.price();
                p.hi_ms = now_ms();
                if p.graduated {
                    p.reason = Some(Reason::Complete);
                } else if p.its_sold {
                    p.reason = Some(Reason::ItsSell);
                }
            }
            println!(
                "long fill #{} {} tokens {} paid {} (vs its price {:+.1}%) landed at its slot +{}{}",
                p.id,
                m8(&mint),
                p.tokens,
                sol(lam),
                (p.its_tokens as f64
                    / p.its_lamports.max(1) as f64
                    / (p.tokens as f64 / (p.stake_lamports.max(1) as f64))
                    - 1.0)
                    * 100.0,
                tx.slot.saturating_sub(p.its_slot),
                match p.reason {
                    Some(Reason::Complete) =>
                        "; the curve completed meanwhile: selling on the pool",
                    Some(Reason::ItsSell) => "; it sold meanwhile: out behind it",
                    _ => "",
                }
            );
        } else if !is_buy {
            let left = tx.token_delta(&me, &mint);
            p.out_anchor = if anchor == c::WSOL_MINT {
                lam.max(0) as u64
            } else {
                anc.max(0) as u64
            };
            if left < 0 {
                p.state = State::Closed;
                p.closed_ms = now;
                p.tokens = 0;
                let held = now.saturating_sub(p.seen_ms) / 1000;
                println!(
                    "long closed #{} {} {} net {} SOL ({:+.1}%) held {}s peak {:.2}x",
                    p.id,
                    m8(&mint),
                    p.reason.map_or("?", Reason::name),
                    sol(p.net_lamports as i128),
                    p.net_lamports as f64 / p.stake_lamports.max(1) as f64 * 100.0,
                    held,
                    p.peak
                );
                let rec = serde_json::to_string(&*p).unwrap_or_default();
                let (paper, net) = (p.paper, p.net_lamports);
                if let Ok(mut f) = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(&self.closed_path)
                {
                    let _ = writeln!(f, "{rec}");
                }
                // the total stop's count, as closed.jsonl has it
                self.count_closed(paper, net);
            }
        }
        self.rewatch();
        self.save();
    }

    // -------------------------------------------------------------- clock
    pub fn on_tick(&mut self, now: u64) {
        // dip watches past their time: no dip, no trade
        if self.dips.iter().any(|(_, dl)| now > *dl) {
            for (d, _) in self.dips.iter().filter(|(_, dl)| now > *dl) {
                println!("long dip-watch {} expired: no dip in {} s", m8(&d.mint), self.cfg.dip_within_s);
            }
            self.dips.retain(|(_, dl)| now <= *dl);
            self.rewatch();
        }
        // old closed positions leave the book here only: nothing below holds
        // an index across it
        self.book.prune(now, 3 * 86_400_000);
        if self.real() && now.saturating_sub(self.last_refresh_ms) > 30_000 {
            self.refresh(false);
        }
        // tp_fast: a price at its low take profit that no trade has marked yet (a fill, a restart) is marked now
        let mut changed = false;
        if let [low, _, _] = self.cfg.tp_fast[..] {
            for p in self.book.positions.iter_mut() {
                if p.state == State::Open && p.low_ms == 0 && !p.is_dip() && p.price() >= low {
                    p.low_ms = now;
                    changed = true;
                }
            }
        }
        enum Act {
            PaperFill,
            PaperClose,
            Chase(bool),
            Exit(Reason),
        }
        let cfg = &self.cfg;
        let slot = self.slot;
        let acts: Vec<(usize, Act)> = self
            .book
            .positions
            .iter()
            .enumerate()
            .filter_map(|(i, p)| match p.state {
                // a paper buy fills once its landing slot is over
                State::Buying if p.paper && slot > p.fill_slot() => Some((i, Act::PaperFill)),
                // a paper sell the same way
                State::Selling if p.paper && slot > p.sell_land_slot => Some((i, Act::PaperClose)),
                // a transaction not seen in time (or out when we started)
                // is asked for, every CHASE_EVERY_MS
                State::Buying
                    if !p.paper
                        && now >= p.next_chase_ms
                        && (p.recovered || now.saturating_sub(p.buy_sent_ms) > BUY_WAIT_MS) =>
                {
                    Some((i, Act::Chase(true)))
                }
                State::Selling
                    if !p.paper
                        && now >= p.next_chase_ms
                        && (p.recovered || now.saturating_sub(p.sell_sent_ms) > SELL_WAIT_MS) =>
                {
                    Some((i, Act::Chase(false)))
                }
                State::Open if now >= p.sell_next_ms => p
                    .reason
                    .filter(|r| matches!(r, Reason::Complete | Reason::ItsSell))
                    // the curve completed while our buy was out: the price
                    // is frozen, no rule of ours would fire (2RR6sfbi)
                    .or_else(|| p.graduated.then_some(Reason::Complete))
                    .or_else(|| {
                        if p.is_dip() {
                            // the dip leg: its own take profit over our fill and its hold, nothing else
                            pos::exit_due_fill(p, now, cfg.dip_take_profit, 0.0, cfg.dip_max_hold_s, true)
                        } else if p.sol_curve && cfg.sol_exits {
                            // a SOL-coin copy with its own exits (sol_exits)
                            pos::exit_due_fill(p, now, cfg.sol_take_profit, cfg.stop, cfg.sol_max_hold_s, cfg.tp_from_fill)
                        } else {
                            let tp = pos::take_profit_of(p, cfg.take_profit, &cfg.tp_fast);
                            pos::exit_due_fill(p, now, tp, cfg.stop, cfg.max_hold_s, cfg.tp_from_fill)
                        }
                    })
                    .or_else(|| {
                        (!p.is_dip())
                            .then(|| {
                                if p.sol_curve && cfg.sol_exits {
                                    pos::signal_due(p, now, &cfg.sol_sell_pressure, cfg.sol_stall_s)
                                } else {
                                    pos::signal_due(p, now, &cfg.sell_pressure, cfg.stall_s)
                                }
                            })
                            .flatten()
                    })
                    // the trailing stop, on the copy leg only
                    .or_else(|| (!p.is_dip()).then(|| pos::trail_due(p, &cfg.trail)).flatten())
                    .map(|r| (i, Act::Exit(r))),
                _ => None,
            })
            .collect();
        // a paper buy is refused past max_premium as the real one is (its
        // min_out), at the fee a landed failure pays (the tip transfer reverts)
        let max_premium = self.cfg.max_premium;
        let refused_fee = 5_000 + self.cfg.cu_limit as u64 * self.cfg.buy_cu_price / 1_000_000;
        for (i, a) in acts {
            match a {
                Act::PaperFill => {
                    let p = &mut self.book.positions[i];
                    let share = p.stake_lamports as f64 / p.its_lamports.max(1) as f64;
                    // its quote in is what the curve took, fees apart (the
                    // event reports it before fees), and its SOL value is
                    // all it spent: our share of the quote buys tokens at
                    // the curve's rate with no fee off it again
                    let q = (p.its_quote_in as f64 * share) as u64;
                    p.tokens = pos::curve_buy(p.vt, p.vq, q, 0);
                    p.quote_in = q;
                    let min_out = pos::buy_min_out(p.vt_ref, p.vq_ref, q, max_premium);
                    if p.tokens < min_out {
                        p.state = State::Failed;
                        p.costs = refused_fee;
                        p.net_lamports = -(refused_fee as i64);
                        p.closed_ms = now;
                        println!(
                            "long paper-refused #{} {}: at {:.3}x its price, {} tokens under min_out {} (max_premium {})",
                            p.id,
                            &p.mint[..8],
                            p.price(),
                            p.tokens,
                            min_out,
                            max_premium
                        );
                        changed = true;
                        continue;
                    }
                    p.state = State::Open;
                    p.entry_px = p.price();
                    p.hi_ms = now;
                    // what happened while the buy was out (paper too)
                    if p.graduated {
                        p.reason = Some(Reason::Complete);
                    } else if p.its_sold {
                        p.reason = Some(Reason::ItsSell);
                    }
                    println!(
                        "long paper-fill #{} {} tokens {} at {:.3}x its price",
                        p.id,
                        &p.mint[..8],
                        p.tokens,
                        p.price()
                    );
                    changed = true;
                }
                Act::PaperClose => {
                    self.paper_close(i, now);
                    changed = true;
                }
                Act::Chase(buy) => changed |= self.chase(i, buy),
                Act::Exit(r) => {
                    self.exit(i, r, now);
                    changed = true;
                }
            }
        }
        // the hybrid exit (Dec 1): a file named for the coin in `SELL/`, put
        // there by the box's rugsnipe-hybrid helper, sells an open copy now;
        // every file is removed once read (a coin not open here is ignored)
        if now.saturating_sub(self.last_hybrid_ms) >= 100
            && self.book.positions.iter().any(|p| p.state == State::Open)
        {
            self.last_hybrid_ms = now;
            let dir = std::path::Path::new(&self.cfg.state_dir).join("SELL");
            if let Ok(rd) = std::fs::read_dir(&dir) {
                let names: Vec<String> = rd
                    .filter_map(|e| e.ok())
                    .filter_map(|e| e.file_name().into_string().ok())
                    .collect();
                for name in names {
                    let _ = std::fs::remove_file(dir.join(&name));
                    if let Some(i) = self.book.positions.iter().position(|p| {
                        p.state == State::Open && p.mint == name && !p.is_dip() && now >= p.sell_next_ms
                    }) {
                        println!("long hybrid #{} {}: the helper's sell signal", self.book.positions[i].id, &name[..8.min(name.len())]);
                        self.exit(i, Reason::Hybrid, now);
                        changed = true;
                    }
                }
            }
        }
        // an exit decided by a fill in this tick (the curve completed, or it
        // sold, while our buy was out) goes now, not after the next message
        let due: Vec<(usize, Reason)> = self
            .book
            .positions
            .iter()
            .enumerate()
            .filter(|(_, p)| p.state == State::Open && now >= p.sell_next_ms)
            .filter_map(|(i, p)| {
                p.reason
                    .filter(|r| matches!(r, Reason::Complete | Reason::ItsSell))
                    .map(|r| (i, r))
            })
            .collect();
        for (i, r) in due {
            self.exit(i, r, now);
            changed = true;
        }
        if changed {
            self.rewatch();
            self.save();
        } else if now.saturating_sub(self.last_save_ms) > 30_000 {
            self.save();
        }
    }

    fn exit(&mut self, i: usize, r: Reason, now: u64) {
        let p = &mut self.book.positions[i];
        p.reason = Some(r);
        let px = p.price();
        if p.paper {
            // a paper sell lands like a paper buy: on the state at the end
            // of `paper_land_slots` after the trade that fired the exit
            // (2026-10-28: it closed on the firing trade's own state, which
            // a real sell never gets)
            p.state = State::Selling;
            p.sell_sent_ms = now;
            p.sell_land_slot = self.slot + self.cfg.paper_land_slots;
            println!(
                "long paper-sell #{} {} {} at {:.2}x; fills at the end of slot +{}",
                p.id,
                &p.mint[..8],
                r.name(),
                px,
                self.cfg.paper_land_slots
            );
            return;
        }
        let (id, mint, tries) = (p.id, p.mint.clone(), p.sell_tries);
        let t0 = std::time::Instant::now();
        match self.send_sell(i) {
            Ok(sigs) => {
                let sig = sigs.first().cloned().unwrap_or_default();
                let p = &mut self.book.positions[i];
                p.state = State::Selling;
                p.sell_sent_ms = now;
                p.sell_sigs.extend(sigs);
                println!(
                    "long sell #{id} {} {} at {px:.2}x try {tries} sent {} in {} ms",
                    &mint[..8],
                    r.name(),
                    &sig[..8],
                    t0.elapsed().as_millis()
                );
            }
            Err(e) => {
                // not sent: no floor change (nothing landed), a short wait
                let p = &mut self.book.positions[i];
                p.send_fails += 1;
                p.sell_next_ms = now + 1_000 * p.send_fails.min(5) as u64;
                eprintln!(
                    "long sell #{id} {}: not sent ({e}); send failure {} (retry in {} s)",
                    &mint[..8],
                    p.send_fails,
                    p.send_fails.min(5)
                );
            }
        }
    }

    /// The fees a paper round trip pays: both transactions' base and
    /// priority fees and both tips.
    fn paper_fees(&self) -> u64 {
        2 * 5_000
            + self.cfg.cu_limit as u64 * (self.cfg.buy_cu_price + self.cfg.sell_cu_price)
                / 1_000_000
            + self.cfg.buy_tip_lamports
            + self.cfg.sell_tip_lamports
    }

    /// A paper position's result if sold on the curve as it is now
    /// (lamports): our tokens back into it, the route's other hops at our
    /// own fill's rate, less `fees`.
    fn paper_net(p: &Position, fees: u64) -> i64 {
        let quote_out = pos::curve_sell_paper(p.vt, p.vq, p.tokens, p.fee(CURVE_FEE_BPS)) as f64;
        let back = quote_out * p.stake_lamports as f64 / p.quote_in.max(1) as f64;
        back as i64 - p.stake_lamports as i64 - fees as i64
    }

    /// A paper sell at the end of its landing slot: the curve as it is then,
    /// our tokens sold back into it.
    fn paper_close(&mut self, i: usize, now: u64) {
        let fees = self.paper_fees();
        let p = &mut self.book.positions[i];
        let r = p.reason.unwrap_or(Reason::Manual);
        let px = p.price();
        let net = Self::paper_net(p, fees);
        p.out_lamports = (net + p.stake_lamports as i64 + fees as i64).max(0) as u64;
        p.net_lamports = net;
        p.state = State::Closed;
        p.closed_ms = now;
        println!(
            "long paper-closed #{} {} {} at {:.2}x net {} SOL ({:+.1}%) held {}s peak {:.2}x",
            p.id,
            &p.mint[..8],
            r.name(),
            px,
            sol(p.net_lamports as i128),
            p.net_lamports as f64 / p.stake_lamports.max(1) as f64 * 100.0,
            now.saturating_sub(p.seen_ms) / 1000,
            p.peak
        );
        let rec = serde_json::to_string(&*p).unwrap_or_default();
        let (paper, net) = (p.paper, p.net_lamports);
        if let Ok(mut f) = std::fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(&self.closed_path)
        {
            let _ = writeln!(f, "{rec}");
        }
        // the total stop's count, as closed.jsonl has it
        self.count_closed(paper, net);
    }

    /// A buy or sell not seen landed in time: ask the chain. Only the
    /// signatures not booked yet are read (2026-10-28: it re-read the first
    /// landed one, an old failed sell, and never the newer one), a landed
    /// success first.
    fn chase(&mut self, i: usize, buy: bool) -> bool {
        let now = now_ms();
        let p = &mut self.book.positions[i];
        p.next_chase_ms = now + CHASE_EVERY_MS;
        p.recovered = false;
        let sigs: Vec<String> = if buy {
            p.buy_sig.iter().cloned().collect()
        } else {
            p.sell_sigs.clone()
        }
        .into_iter()
        .filter(|s| !p.applied.contains(s))
        .collect();
        if sigs.is_empty() {
            return false;
        }
        let st = match self.rpc.statuses(&sigs) {
            Ok(s) => s,
            Err(_) => return false,
        };
        // landed: read every one as the feed would have, the successes first
        let mut landed: Vec<(&String, bool)> = sigs
            .iter()
            .zip(&st)
            .filter_map(|(s, r)| r.as_ref().map(|r| (s, r.is_ok())))
            .collect();
        landed.sort_by_key(|(_, ok)| !ok);
        let mut applied = false;
        for (s, _) in landed {
            if let Ok(v) = self.rpc.transaction(s) {
                if let Ok(tx) = TxLite::from_rpc_json(&v) {
                    self.on_ours(&tx);
                    applied = true;
                }
            }
        }
        if applied {
            return true;
        }
        // nothing landed: the blockhash is past its life after ~60 s
        let p = &mut self.book.positions[i];
        let age = now.saturating_sub(if buy { p.buy_sent_ms } else { p.sell_sent_ms });
        if age < DROP_AFTER_MS {
            return false;
        }
        if buy {
            p.state = State::Failed;
            p.dropped = true;
            p.closed_ms = now;
            println!("long buy-dropped #{} {}", p.id, &p.mint[..8]);
        } else {
            // not a landed failure: the floor stays
            p.state = State::Open;
            p.send_fails += 1;
            println!(
                "long sell-dropped #{} {} (send failure {}; retried)",
                p.id,
                &p.mint[..8],
                p.send_fails
            );
        }
        true
    }

    /// Balances (SOL, floats) and the oracle's view of the floats.
    fn refresh(&mut self, log: bool) {
        self.last_refresh_ms = now_ms();
        if !self.real() {
            return;
        }
        if let Ok(b) = self.rpc.balance(&self.me) {
            self.sol_balance = b;
        }
        for f in self
            .anchors
            .clone()
            .into_iter()
            .filter(|a| *a != c::WSOL_MINT)
        {
            let prog =
                route::Chain::mint_program(&mut self.rpc, &f).unwrap_or(c::SPL_TOKEN_PROGRAM_ID);
            if let Ok(b) = self.rpc.token_balance(&self.me, &f, &prog) {
                self.floats.insert(f, b);
            }
        }
        if log {
            let fl: Vec<String> = self
                .floats
                .iter()
                .map(|(m, b)| {
                    let v = self
                        .oracle
                        .lamports_per_unit(m)
                        .map_or("?".into(), |p| format!("{:.3}", *b as f64 * p / 1e9));
                    format!("{} {} ({v} SOL)", m8(m), b)
                })
                .collect();
            println!(
                "long wallet {} SOL {:.4} floats [{}]",
                self.me,
                self.sol_balance as f64 / 1e9,
                fl.join(", ")
            );
        }
    }

    /// After a restart: live positions whose transactions were in flight.
    pub fn recover(&mut self) {
        let live = self.book.live().count();
        if live > 0 {
            println!("long recover: {live} live position(s)");
        }
        // its buys we already copied (a second buy of a coin is not copied
        // for an hour), rebuilt from the book
        for p in &self.book.positions {
            self.its_bought.insert(p.mint_pk(), p.seen_ms);
        }
        // a transaction out when we stopped: ask the chain for it at once,
        // but give it up only by its real age (2026-10-28: the send time
        // was zeroed, so a buy in flight was dropped on the first tick)
        for p in self.book.positions.iter_mut() {
            if !p.paper && matches!(p.state, State::Buying | State::Selling) {
                p.recovered = true;
                p.next_chase_ms = 0;
            }
        }
        // a buy given up shortly before the stop may have landed while we
        // were down: read it from the chain (a landed one reopens)
        let now = now_ms();
        let late: Vec<String> = self
            .book
            .positions
            .iter()
            .filter(|p| p.dropped && !p.paper && now.saturating_sub(p.closed_ms) < 600_000)
            .filter_map(|p| p.buy_sig.clone())
            .collect();
        for sig in late {
            if let Ok(v) = self.rpc.transaction(&sig) {
                if let Ok(tx) = TxLite::from_rpc_json(&v) {
                    self.on_ours(&tx);
                }
            }
        }
        self.rewatch();
    }
}
