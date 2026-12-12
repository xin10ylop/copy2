//! Positions: from the trigger to the close, the exit rule, the paper fill
//! and the file that keeps them across restarts.
//!
//! **The exit rule** (docs/20): the curve price against the price its buy
//! left, without our own tokens (`(vt_ref / (vt + ours))^2`): take profit
//! at `take_profit`, stop at `stop`, and `max_hold_s` after its buy; and
//! the two signals (`signal_due`): other traders selling more than they buy,
//! and no new high for a while.
//! A paper position's tokens are not out of the live curve, so nothing is
//! added back.

use std::collections::VecDeque;

use pump_codec::multihop::{Hop, Route, Venue};
use pump_codec::Pubkey;
use serde::{Deserialize, Serialize};

/// Where a position is.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum State {
    /// The buy is out (paper: waiting for the landing slot to end).
    Buying,
    Open,
    /// A sell is out.
    Selling,
    Closed,
    /// The buy did not land, or failed.
    Failed,
}

/// Why it sold.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Reason {
    Tp,
    Stop,
    Time,
    /// The curve completed (the coin graduates): out at once.
    Complete,
    /// It sold the coin before any rule of ours fired: out behind it (the
    /// backtest's price path ends at its sale, so its copies sell there).
    #[serde(rename = "its_sell")]
    ItsSell,
    /// By hand (`rugsnipe-long sell`).
    Manual,
    /// Other traders sold more than they bought (`sell_pressure`).
    #[serde(rename = "sell_pressure")]
    Pressure,
    /// No new high for `stall_s` seconds.
    Stall,
    /// The trailing stop (`trail`): `drop` under the high, once it passed `arm`.
    Trail,
    /// The hybrid exit (Dec 1): the box's `rugsnipe-hybrid` helper put a file named
    /// for the coin in the unit's `SELL/` folder (its run-or-dump model said dump,
    /// the copy under 2x our fill; `analysis/research/2026-11-30/features/`).
    Hybrid,
}

impl Reason {
    pub fn name(self) -> &'static str {
        match self {
            Self::Tp => "take_profit",
            Self::Stop => "stop",
            Self::Time => "time",
            Self::Complete => "complete",
            Self::ItsSell => "its_sell",
            Self::Manual => "manual",
            Self::Pressure => "sell_pressure",
            Self::Stall => "stall",
            Self::Trail => "trail",
            Self::Hybrid => "hybrid",
        }
    }
}

/// A hop, stored.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct HopRec {
    pub curve: bool,
    pub accounts: [String; 5],
}

/// See the module docs. Keys are base58 strings (the file is read by
/// `check.sh` too).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Position {
    pub id: u64,
    pub paper: bool,
    pub mint: String,
    pub quote_mint: String,
    #[serde(default)]
    pub quote_program: String,
    pub coin_program: String,
    pub anchor: String,
    pub anchor_program: String,
    pub route_input: String,
    pub route: Vec<HopRec>,
    pub how: String,
    /// Its buy.
    pub its_sig: String,
    pub its_slot: u64,
    pub its_lamports: u64,
    pub its_quote_in: u64,
    pub its_tokens: u64,
    /// Unix ms we saw its buy (the hold clock starts there).
    pub seen_ms: u64,
    /// The curve after its buy: the exits' reference.
    pub vt_ref: u64,
    pub vq_ref: u64,
    /// Our side: the anchor we put in, its SOL value, the tokens we got.
    pub amount_in: u64,
    pub stake_lamports: u64,
    pub tokens: u64,
    pub state: State,
    pub buy_sig: Option<String>,
    pub buy_sent_ms: u64,
    pub sell_sigs: Vec<String>,
    pub sell_sent_ms: u64,
    pub sell_tries: u32,
    pub reason: Option<Reason>,
    /// The latest curve state seen and when.
    pub vt: u64,
    pub vq: u64,
    pub last_slot: u64,
    pub peak: f64,
    /// Out: anchor received, its SOL value, the result after every fee and
    /// tip we paid (lamports, signed).
    pub out_anchor: u64,
    pub out_lamports: u64,
    pub net_lamports: i64,
    pub closed_ms: u64,
    /// Lamports paid in fees on failed transactions of this position (live).
    pub costs: u64,
    /// Quote our curve trade paid (live: from our fill; paper: estimated):
    /// with `amount_in`, the rate of the route's other hops.
    #[serde(default)]
    pub quote_in: u64,
    /// Live: no sell is sent before this (unix ms): failed sells back off
    /// ([`sell_backoff_ms`]).
    #[serde(default)]
    pub sell_next_ms: u64,
    /// Live: the buy was given up unseen (not landed in time). If it lands
    /// after all, the position reopens on its tokens.
    #[serde(default)]
    pub dropped: bool,
    /// The coin's curve completed (seen on a trade of it, in any state): its
    /// sells go to the canonical PumpSwap pool.
    #[serde(default)]
    pub graduated: bool,
    /// Paper: the slot whose end state the buy fills on (0 on a record from
    /// before it: its slot + 1).
    #[serde(default)]
    pub land_slot: u64,
    /// Our transactions already booked (signatures): a second delivery of
    /// one, by the feed or by a chain check, changes nothing.
    #[serde(default)]
    pub applied: Vec<String>,
    /// Live: sells that could not be sent, or were never seen and given
    /// up. Not landed failures: those are `sell_tries`, the only ones that
    /// lower the floor.
    #[serde(default)]
    pub send_fails: u32,
    /// It sold the coin while our buy was still out: out behind it once
    /// the buy fills.
    #[serde(default)]
    pub its_sold: bool,
    /// The curve's fee on its trade, basis points (0: the engine's
    /// estimate).
    #[serde(default)]
    pub fee_bps: u32,
    /// Paper: the slot whose end state a sell fills on (0: no sell out).
    #[serde(default)]
    pub sell_land_slot: u64,
    /// When not following its sell (`follow_its_sell = false`): the price
    /// multiple at its sale and what selling behind it would have made
    /// (lamports, paper-priced), for the record.
    #[serde(default)]
    pub its_sell_px: f64,
    #[serde(default)]
    pub its_sell_net: i64,
    /// Live: no chain check of an unseen transaction before this (unix ms).
    #[serde(skip)]
    pub next_chase_ms: u64,
    /// Live: loaded from the book with a transaction out: check it at once,
    /// whatever its age.
    #[serde(skip)]
    pub recovered: bool,
    /// The price multiple at our fill, without our own tokens (0: not
    /// filled yet). `stall_s` counts once the price is back at it.
    #[serde(default)]
    pub entry_px: f64,
    /// The high since our fill (0: no trade since) and when it was made
    /// (unix ms).
    #[serde(default)]
    pub hi: f64,
    #[serde(default)]
    pub hi_ms: u64,
    /// `tp_fast`: when the price first reached its low take profit since our fill (unix ms; 0 = not yet).
    #[serde(default)]
    pub low_ms: u64,
    /// A coin on a SOL-priced curve (the ladder flip): bought and sold with
    /// pump's own SOL instructions (`txb::sol_buy_ixs` / `sol_sell_ixs`); its
    /// stored route is the one curve hop, so a graduation sells in its pool.
    #[serde(default)]
    pub sol_curve: bool,
    /// The leg (Nov 19): "" = the copy (bought right behind its buy), "dip" = the dip entry (`dip_drop`), with its own
    /// exits (`dip_take_profit` over our fill, `dip_max_hold_s`, nothing else) and its own `max_open` count.
    #[serde(default)]
    pub leg: String,
    /// The other traders' trades on the coin while we hold it, (unix ms,
    /// a sell): the last minutes only (`sell_pressure`). Not kept across a
    /// restart.
    #[serde(skip)]
    pub flow: VecDeque<(u64, bool)>,
}

/// How long to wait before the next sell of a position after `tries` failed
/// ones that cost `costs` lamports: the first three go at once (the exit
/// matters and the floor drops with each), then 5 s, 30 s and 2 min; past
/// `cap` lamports of failed fees, every 10 min. Never given up: the coins
/// stay sold-for eventually, but a sell that keeps failing (2026-10-27, the
/// hot bot's 2RR6sfbi: 405 failed sells, 0.09 SOL) can no longer spend fast.
pub fn sell_backoff_ms(tries: u32, costs: u64, cap: u64) -> u64 {
    if cap > 0 && costs >= cap {
        return 600_000;
    }
    match tries {
        0..=2 => 0,
        3..=5 => 5_000,
        6..=9 => 30_000,
        _ => 120_000,
    }
}

impl Position {
    /// The dip leg (`leg == "dip"`).
    pub fn is_dip(&self) -> bool {
        self.leg == "dip"
    }
    /// Paper: the slot whose end state the buy fills on.
    pub fn fill_slot(&self) -> u64 {
        if self.land_slot > 0 {
            self.land_slot
        } else {
            self.its_slot + 1
        }
    }
    pub fn mint_pk(&self) -> Pubkey {
        self.mint.parse().unwrap_or_default()
    }
    pub fn pk(s: &str) -> Pubkey {
        s.parse().unwrap_or_default()
    }

    /// The buy route, rebuilt.
    pub fn buy_route(&self) -> Option<Route> {
        let hops = self
            .route
            .iter()
            .map(|h| {
                let mut a = [Pubkey::default(); 5];
                for (k, s) in h.accounts.iter().enumerate() {
                    a[k] = s.parse().ok()?;
                }
                let mut hop = Hop::from_accounts(a);
                hop.venue = if h.curve { Venue::Curve } else { Venue::Pool };
                Some(hop)
            })
            .collect::<Option<Vec<_>>>()?;
        Route::new(self.route_input.parse().ok()?, hops).ok()
    }

    pub fn store_route(r: &Route) -> (String, Vec<HopRec>) {
        (
            r.input.to_string(),
            r.hops
                .iter()
                .map(|h| HopRec {
                    curve: h.venue == Venue::Curve,
                    accounts: h.accounts().map(|k| k.to_string()),
                })
                .collect(),
        )
    }

    /// Counts against `max_open`.
    pub fn live(&self) -> bool {
        matches!(self.state, State::Buying | State::Open | State::Selling)
    }

    /// The curve's fee for this coin, basis points: from its trade event,
    /// else `default`.
    pub fn fee(&self, default: u32) -> u32 {
        if self.fee_bps > 0 {
            self.fee_bps
        } else {
            default
        }
    }

    /// Whether `sig` was booked already; marks it booked.
    pub fn apply(&mut self, sig: &str) -> bool {
        if self.applied.iter().any(|s| s == sig) {
            return false;
        }
        self.applied.push(sig.to_string());
        true
    }

    /// The price ratio now (without our tokens on a real position).
    pub fn price(&self) -> f64 {
        let ours = if self.paper { 0 } else { self.tokens };
        pump_codec::multihop::curve_price_ratio(self.vt_ref, self.vt, ours)
    }
}

/// A signal exit due now, if any (analysis/research/2026-11-16/signals/):
/// `pressure` = [n, w, from]: the other traders' sells outnumber their buys
/// by `n` or more over the `w` seconds up to their latest trade, `from`
/// seconds or more after its buy (checked as of that trade, as the backtest
/// checks it at each trade); `stall_s`: the price has made no new high for
/// that long, once it has been back at our fill price. Either off when
/// empty / 0.
pub fn signal_due(p: &Position, now_ms: u64, pressure: &[u64], stall_s: u64) -> Option<Reason> {
    if p.state != State::Open {
        return None;
    }
    if let (&[n, w, from], Some(&(last, _))) = (pressure, p.flow.back()) {
        if last.saturating_sub(p.seen_ms) >= from * 1000 {
            let net: i64 = p
                .flow
                .iter()
                .filter(|(t, _)| last.saturating_sub(*t) <= w * 1000)
                .map(|(_, sell)| if *sell { 1 } else { -1 })
                .sum();
            if net >= n as i64 {
                return Some(Reason::Pressure);
            }
        }
    }
    if stall_s > 0
        && p.entry_px > 0.0
        && p.hi >= p.entry_px
        && now_ms.saturating_sub(p.hi_ms) >= stall_s * 1000
    {
        return Some(Reason::Stall);
    }
    None
}

/// The trailing stop due now, if any (`trail` = [arm, drop], [] off): the price
/// is `drop` under its high since our fill, once that high reached `arm` times
/// the price its buy left (analysis/research/2026-11-27/exits_all/out/bp/, `T`).
pub fn trail_due(p: &Position, trail: &[f64]) -> Option<Reason> {
    if p.state != State::Open {
        return None;
    }
    match *trail {
        [arm, drop] if p.hi >= arm && p.price() <= p.hi * (1.0 - drop) => Some(Reason::Trail),
        _ => None,
    }
}

/// The copy leg's take profit (`tp_fast` = [low, within_s, high], [] = `take_profit`): `high` when the price first
/// reached `low` within `within_s` seconds of its buy (`low_ms`, set by the engine as it sees the price), else `low`.
pub fn take_profit_of(p: &Position, take_profit: f64, tp_fast: &[f64]) -> f64 {
    match *tp_fast {
        [_, within_s, high] if p.low_ms > 0 && p.low_ms.saturating_sub(p.seen_ms) as f64 <= within_s * 1000.0 => high,
        [low, _, _] => low,
        _ => take_profit,
    }
}

/// The exit due now, if any.
pub fn exit_due(
    p: &Position,
    now_ms: u64,
    take_profit: f64,
    stop: f64,
    max_hold_s: u64,
) -> Option<Reason> {
    exit_due_fill(p, now_ms, take_profit, stop, max_hold_s, false)
}

/// `exit_due`, with the take profit over our own fill price when
/// `from_fill` (the ladder flip: +20% over what we paid) instead of over the
/// price its buy left.
pub fn exit_due_fill(
    p: &Position,
    now_ms: u64,
    take_profit: f64,
    stop: f64,
    max_hold_s: u64,
    from_fill: bool,
) -> Option<Reason> {
    if p.state != State::Open {
        return None;
    }
    let px = p.price();
    let base = if from_fill && p.entry_px > 0.0 { p.entry_px } else { 1.0 };
    if px >= take_profit * base {
        Some(Reason::Tp)
    } else if stop > 0.0 && px <= stop && px > 0.0 {
        Some(Reason::Stop)
    } else if now_ms.saturating_sub(p.seen_ms) >= max_hold_s * 1000 {
        Some(Reason::Time)
    } else {
        None
    }
}

/// Curve buy with `quote_in` (fee off the input) at `(vt, vq)`: tokens out.
pub fn curve_buy(vt: u64, vq: u64, quote_in: u64, fee_bps: u32) -> u64 {
    pump_codec::multihop::cp_out(vq, vt, quote_in, fee_bps)
}

/// The fewest tokens our buy of `quote_in` (net of the fee) may return: the
/// curve's own quote at `(vt_post, vq_post)`, the state its buy left, once
/// the price is `1 + max_premium` times higher. That is the backtest's
/// limit (`grid.py`: the price before our fill against the price its buy
/// left), and it does not move with our stake, since our own impact is
/// inside the quote. Until 2026-10-29 the floor was its average price plus
/// the premium, which its own buy and our size ate into (about 7% at
/// 0.5 SOL on a fresh curve: two real buys were refused at about 1.17x).
/// On a constant-product curve a price `f` times higher is
/// `(vt / sqrt f, vq * sqrt f)`.
pub fn buy_min_out(vt_post: u64, vq_post: u64, quote_in: u64, max_premium: f64) -> u64 {
    let f = (1.0 + max_premium.max(0.0)).sqrt();
    let vt = (vt_post as f64 / f) as u64;
    let vq = (vq_post as f64 * f) as u64;
    curve_buy(vt, vq, quote_in, 0)
}

/// Selling `tokens` into a live curve at `(vt, vq)` that already has them
/// out (a real position: our buy is in the curve's state): the quote that
/// comes back, the fee off the output.
pub fn curve_sell_live(vt: u64, vq: u64, tokens: u64, fee_bps: u32) -> u64 {
    if tokens == 0 || vt == 0 {
        return 0;
    }
    let k = vt as u128 * vq as u128;
    let gross = (vq as u128).saturating_sub(k / (vt as u128 + tokens as u128));
    (gross * (10_000 - fee_bps.min(10_000) as u128) / 10_000) as u64
}

/// Selling `tokens` that the live curve at `(vt, vq)` never saw (a paper
/// position): the curve as it would be with them out is `vt - tokens`, and
/// selling brings it back to `vt`.
pub fn curve_sell_paper(vt: u64, vq: u64, tokens: u64, fee_bps: u32) -> u64 {
    if tokens == 0 || vt == 0 {
        return 0;
    }
    let k = vt as u128 * vq as u128;
    let vt_with = (vt as u128).saturating_sub(tokens as u128).max(1);
    let gross = (k / vt_with).saturating_sub(vq as u128);
    (gross * (10_000 - fee_bps.min(10_000) as u128) / 10_000) as u64
}

/// The positions file (`positions.json`, rewritten whole on each change).
#[derive(Debug, Default, Serialize, Deserialize)]
pub struct Book {
    pub next_id: u64,
    pub positions: Vec<Position>,
}

impl Book {
    pub fn load(path: &std::path::Path) -> Result<Self, String> {
        match std::fs::read_to_string(path) {
            Ok(s) => serde_json::from_str(&s).map_err(|e| format!("{}: {e}", path.display())),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(Self::default()),
            Err(e) => Err(format!("{}: {e}", path.display())),
        }
    }

    pub fn save(&self, path: &std::path::Path) -> Result<(), String> {
        let tmp = path.with_extension("json.tmp");
        std::fs::write(
            &tmp,
            serde_json::to_vec_pretty(self).map_err(|e| e.to_string())?,
        )
        .map_err(|e| e.to_string())?;
        std::fs::rename(&tmp, path).map_err(|e| e.to_string())
    }

    pub fn live(&self) -> impl Iterator<Item = &Position> {
        self.positions.iter().filter(|p| p.live())
    }

    /// The UTC day's result so far (lamports): positions closed or failed
    /// (a refused buy's fee) in the day of `now_ms`, plus the failed-
    /// transaction fees of the live ones (the stuck-coin lesson: a coin
    /// whose sells keep failing costs money before it closes).
    pub fn realized_today(&self, now_ms: u64, paper: bool) -> i64 {
        let day = now_ms / 86_400_000;
        self.positions
            .iter()
            .filter(|p| p.paper == paper)
            .map(|p| match p.state {
                State::Closed | State::Failed if p.closed_ms / 86_400_000 == day => p.net_lamports,
                State::Buying | State::Open | State::Selling => -(p.costs as i64),
                _ => 0,
            })
            .sum()
    }

    /// Drop closed positions older than `keep_ms` (the journal keeps them).
    pub fn prune(&mut self, now_ms: u64, keep_ms: u64) {
        self.positions
            .retain(|p| p.live() || now_ms.saturating_sub(p.closed_ms.max(p.seen_ms)) < keep_ms);
    }
}

/// Whether a sale also closes the coin's token account: on its first two tries, and never
/// while another unit on the same wallet still holds the coin (the close would fail on its
/// tokens and cost the sale a try; Nov 18, two units on one wallet).
pub fn close_on_sale(sell_tries: u32, other_unit_holds: bool) -> bool {
    sell_tries < 2 && !other_unit_holds
}

#[cfg(test)]
mod tests {
    #[test]
    fn a_sale_keeps_the_account_while_the_other_unit_holds_the_coin() {
        assert!(super::close_on_sale(0, false));
        assert!(super::close_on_sale(1, false));
        assert!(!super::close_on_sale(2, false), "the third try never closes (as before)");
        assert!(!super::close_on_sale(0, true), "the other unit's tokens are in the account");
    }

    #[test]
    fn the_buy_floor_is_the_curve_at_the_premium_over_the_price_its_buy_left() {
        // a fresh v2 curve after its 1.5 SOL buy: 31.48 SOL of virtual quote,
        // 1.0225e9 tokens of 6 decimals
        let (vt, vq) = (1_022_500_000_000_000u64, 31_481_000_000u64);
        let exact = super::curve_buy(vt, vq, 500_000_000, 0);
        assert_eq!(super::buy_min_out(vt, vq, 500_000_000, 0.0), exact);
        // 25% over its price buys about a fifth fewer tokens
        let r = super::buy_min_out(vt, vq, 500_000_000, 0.25) as f64 / exact as f64;
        assert!(r > 0.79 && r < 0.81, "{r}");
        // the floor scales with the stake, our own impact apart
        let small = super::buy_min_out(vt, vq, 100_000_000, 0.25) as f64;
        let big = super::buy_min_out(vt, vq, 1_000_000_000, 0.25) as f64;
        assert!(big / small > 9.6 && big / small < 10.0, "{}", big / small);
    }

    use super::*;

    #[test]
    fn failed_sells_back_off_and_the_cap_slows_them_to_ten_minutes() {
        assert_eq!(sell_backoff_ms(0, 0, 10_000_000), 0);
        assert_eq!(sell_backoff_ms(2, 600_000, 10_000_000), 0);
        assert_eq!(sell_backoff_ms(3, 900_000, 10_000_000), 5_000);
        assert_eq!(sell_backoff_ms(7, 2_100_000, 10_000_000), 30_000);
        assert_eq!(sell_backoff_ms(12, 3_600_000, 10_000_000), 120_000);
        assert_eq!(sell_backoff_ms(40, 10_000_000, 10_000_000), 600_000);
        // no cap: never slower than 2 min
        assert_eq!(sell_backoff_ms(1_000, u64::MAX, 0), 120_000);
        // the worst hour after the cap: 6 failed sells (about 0.002 SOL)
        assert_eq!(3_600_000 / sell_backoff_ms(50, 20_000_000, 10_000_000), 6);
    }

    fn pos() -> Position {
        Position {
            id: 1,
            paper: false,
            mint: String::new(),
            quote_mint: String::new(),
            quote_program: String::new(),
            coin_program: String::new(),
            anchor: String::new(),
            anchor_program: String::new(),
            route_input: String::new(),
            route: vec![],
            how: String::new(),
            its_sig: String::new(),
            its_slot: 0,
            its_lamports: 0,
            its_quote_in: 0,
            its_tokens: 0,
            seen_ms: 1_000,
            vt_ref: 1_000_000,
            vq_ref: 1_000,
            amount_in: 0,
            stake_lamports: 0,
            tokens: 0,
            state: State::Open,
            buy_sig: None,
            buy_sent_ms: 0,
            sell_sigs: vec![],
            sell_sent_ms: 0,
            sell_tries: 0,
            reason: None,
            vt: 1_000_000,
            vq: 1_000,
            last_slot: 0,
            peak: 1.0,
            out_anchor: 0,
            out_lamports: 0,
            net_lamports: 0,
            closed_ms: 0,
            costs: 0,
            quote_in: 0,
            sell_next_ms: 0,
            dropped: false,
            graduated: false,
            land_slot: 0,
            applied: vec![],
            send_fails: 0,
            its_sold: false,
            fee_bps: 0,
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
            sol_curve: false,
            leg: String::new(),
        }
    }

    #[test]
    fn sell_pressure_counts_the_last_window_from_its_age() {
        let mut p = pos();
        p.state = State::Open;
        p.seen_ms = 1_000_000;
        let cfg = [5, 60, 30];
        // six sells and one buy in 20 s, from 40 s after its buy: 5 net
        for k in 0..6 {
            p.flow.push_back((1_040_000 + k * 3_000, true));
        }
        p.flow.push_back((1_058_000, false));
        assert_eq!(signal_due(&p, 1_060_000, &cfg, 0), Some(Reason::Pressure));
        assert_eq!(signal_due(&p, 1_060_000, &[], 0), None, "off");
        // one more buy: 4 net, not enough
        p.flow.push_back((1_059_000, false));
        assert_eq!(signal_due(&p, 1_060_000, &cfg, 0), None);
        // the same before 30 s after its buy is not counted
        let mut q = pos();
        q.state = State::Open;
        q.seen_ms = 1_000_000;
        for k in 0..6 {
            q.flow.push_back((1_002_000 + k * 3_000, true));
        }
        assert_eq!(signal_due(&q, 1_020_000, &cfg, 0), None);
        // sells older than the window ahead of the latest trade drop out
        q.flow.push_back((1_100_000, true));
        assert_eq!(signal_due(&q, 1_100_000, &cfg, 0), None);
    }

    #[test]
    fn stall_counts_from_the_last_high_once_back_at_our_fill() {
        let mut p = pos();
        p.state = State::Open;
        p.entry_px = 1.1;
        p.hi = 1.05;
        p.hi_ms = 1_000_000;
        // its high since our fill is under our fill price: not armed
        assert_eq!(signal_due(&p, 1_500_000, &[], 180), None);
        p.hi = 1.6;
        assert_eq!(signal_due(&p, 1_179_000, &[], 180), None);
        assert_eq!(signal_due(&p, 1_180_000, &[], 180), Some(Reason::Stall));
        assert_eq!(signal_due(&p, 1_180_000, &[], 0), None, "off");
    }

    #[test]
    fn exits_on_the_price_without_our_tokens() {
        let mut p = pos();
        assert_eq!(exit_due(&p, 2_000, 2.0, 0.8, 1790), None);
        // the curve at 2x: vt down by 1/sqrt(2)
        p.vt = (1_000_000.0 / 2f64.sqrt()) as u64 - 10;
        assert_eq!(exit_due(&p, 2_000, 2.0, 0.8, 1790), Some(Reason::Tp));
        // our own tokens out of the curve do not count: the same vt with
        // 50k of ours held is under 2x
        p.tokens = 50_000;
        assert_eq!(exit_due(&p, 2_000, 2.0, 0.8, 1790), None);
        // a paper position's tokens are not out of the curve
        p.paper = true;
        assert_eq!(exit_due(&p, 2_000, 2.0, 0.8, 1790), Some(Reason::Tp));
        p.paper = false;
        p.tokens = 0;
        p.vt = (1_000_000.0 / 0.8f64.sqrt()) as u64 + 10;
        assert_eq!(exit_due(&p, 2_000, 2.0, 0.8, 1790), Some(Reason::Stop));
        p.vt = 1_000_000;
        assert_eq!(
            exit_due(&p, 1_000 + 1_790_000, 2.0, 0.8, 1790),
            Some(Reason::Time)
        );
        p.state = State::Selling;
        assert_eq!(exit_due(&p, 1_000 + 1_790_000, 2.0, 0.8, 1790), None);
    }

    #[test]
    fn a_buy_and_sell_on_an_unmoved_curve_returns_less_the_fees() {
        let (vt, vq) = (1_000_000_000_000u64, 30_000_000_000u64);
        let t = curve_buy(vt, vq, 1_000_000_000, 100);
        // live: our buy is in the curve, which is now at vt - t
        let back = curve_sell_live(vt - t, vq + 990_000_000, t, 100);
        assert!(back < 1_000_000_000 && back > 970_000_000, "{back}");
        // paper: the curve never saw our buy
        let back = curve_sell_paper(vt, vq, t, 100);
        assert!(back < 1_000_000_000 && back > 970_000_000, "{back}");
    }

    #[test]
    fn the_book_saves_and_loads_and_counts_today() {
        let dir = std::env::temp_dir().join(format!("long-book-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("positions.json");
        let mut b = Book::load(&path).unwrap();
        let mut p = pos();
        p.state = State::Closed;
        p.net_lamports = -5;
        p.closed_ms = 86_400_000 * 3 + 5;
        b.positions.push(p.clone());
        b.save(&path).unwrap();
        let mut b2 = Book::load(&path).unwrap();
        assert_eq!(b2.positions, vec![p]);
        assert_eq!(b2.realized_today(86_400_000 * 3 + 100, false), -5);
        assert_eq!(b2.realized_today(86_400_000 * 4, false), 0);
        // a refused buy's fee counts on its day; a live position's failed-
        // transaction fees count now
        let mut f = pos();
        f.state = State::Failed;
        f.net_lamports = -605_000;
        f.closed_ms = 86_400_000 * 3 + 7;
        let mut o = pos();
        o.state = State::Open;
        o.net_lamports = -1_000_000_000;
        o.costs = 900_000;
        b2.positions.extend([f, o]);
        assert_eq!(
            b2.realized_today(86_400_000 * 3 + 100, false),
            -5 - 605_000 - 900_000
        );
        // a record from before these fields reads back with them empty
        let p2: Position = serde_json::from_str(&serde_json::to_string(&pos()).unwrap()).unwrap();
        assert!(p2.applied.is_empty() && !p2.its_sold && p2.send_fails == 0);
        std::fs::remove_dir_all(&dir).ok();
    }
}
