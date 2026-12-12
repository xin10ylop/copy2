//! `rugsnipe-long`: see the crate docs (docs/20).
//!
//! ```text
//! rugsnipe-long run [--config /etc/rugsnipe/long.toml]
//!     The service: mode log (paper) or on (real), from long.toml.
//! rugsnipe-long status [--config ...] [--tz +0200] [--last 15] [--chain]
//!     Positions now, today's result (paper and real), the last closed;
//!     `--chain`: the wallet's SOL and floats, results in dollars, and per closed
//!     trade the copied wallet's own result on the coin and when it sold.
//! rugsnipe-long float buy MINT SOL | float sell MINT all|AMOUNT [--config ...]
//!     Buy or sell a float through Jupiter from the long wallet. Selling a
//!     coin that is not a float (an airdrop) books its SOL for `status`.
//! rugsnipe-long float level MINT SOL [--config ...]
//!     Bring a float to a SOL value: buys what is missing or sells the
//!     excess through Jupiter (nothing within 5% of the target).
//! rugsnipe-long send TO SOL|all [--config ...]
//!     Send SOL from the long wallet to TO (funding another bot's wallet):
//!     a plain transfer, refused if it would leave under 0.1 SOL. `all`
//!     empties the wallet: its empty token accounts closed, every lamport sent.
//! rugsnipe-long send-token MINT TO AMOUNT|all [--config ...]
//!     Send a token from the long wallet to TO (AMOUNT in whole tokens, e.g.
//!     1 or 0.5): creates TO's token account if missing (about 0.002 SOL).
//! rugsnipe-long float book SIG [--config ...]
//!     Book a sale already made (its SOL change) for `status`.
//! rugsnipe-long copy [--config /etc/rugsnipe/copier.toml]
//!     The copier (docs/21): several wallets' buys on any venue through
//!     Jupiter (wallet 4's part B, other wallets); mode log (paper) or on.
//! rugsnipe-long copy-status [--config ...] [--tz +0200] [--last 15]
//!     The copier's result by wallet (today, all), open positions, the last closed.
//! rugsnipe-long copy-replay --config ... --rpc URL [--tick-s 30] SIG...
//!     Paper only: the given transactions of the copied wallets through the
//!     copier, at live Jupiter quotes, then its exits ticked for a while (a
//!     check of the whole path without the gRPC feed).
//! rugsnipe-long keygen --out /etc/rugsnipe/keys/long-wallet.json
//!     A new wallet for the long copy (JSON keypair, 0400; prints the address).
//! rugsnipe-long simulate --rpc URL --tx SIG [--user PUBKEY] [--sol 0.02] [--float MINT]...
//!     Its buy SIG copied with our route from the user's wallet, simulated on
//!     the chain now: the buy alone, then buy + sell back in one transaction.
//! ```

use pump_codec::constants as c;
use pump_codec::{pda, Pubkey};
use rugsnipe_long::chain::{token_amount, Rpc};
use rugsnipe_long::config::{LongCfg, Mode};
use rugsnipe_long::detect::{self, Seen};
use rugsnipe_long::engine::Engine;
use rugsnipe_long::oracle::{now_ms, Oracle};
use rugsnipe_long::pos::{Book, State};
use rugsnipe_long::send::Out;
use rugsnipe_long::txb::{self, Fees};
use rugsnipe_long::{feed, keys, route, txlite::TxLite};
use std::time::Duration;

fn arg(args: &[String], k: &str) -> Option<String> {
    args.iter()
        .position(|a| a == k)
        .and_then(|i| args.get(i + 1))
        .cloned()
}

fn args_all(args: &[String], k: &str) -> Vec<String> {
    args.windows(2)
        .filter(|w| w[0] == k)
        .map(|w| w[1].clone())
        .collect()
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let r = match args.first().map(String::as_str) {
        Some("simulate") => simulate(&args[1..]),
        Some("simulate-sell") => simulate_sell(&args[1..]),
        Some("simulate-sol") => simulate_sol(&args[1..]),
        Some("run") => run(&args[1..]),
        Some("status") => status(&args[1..]),
        Some("float") => float(&args[1..]),
        Some("send") => send_sol(&args[1..]),
        Some("send-token") => send_token(&args[1..]),
        Some("keygen") => keygen(&args[1..]),
        Some("copy") => copy_run(&args[1..]),
        Some("copy-status") => copy_status(&args[1..]),
        Some("copy-replay") => copy_replay(&args[1..]),
        _ => Err("usage: rugsnipe-long run|status|copy|copy-status|float buy MINT SOL|float sell MINT all|AMOUNT|simulate ... (see --help in the source docs)".into()),
    };
    if let Err(e) = r {
        eprintln!("rugsnipe-long: {e}");
        std::process::exit(2);
    }
}

fn simulate(args: &[String]) -> Result<(), String> {
    let url = arg(args, "--rpc").ok_or("--rpc URL")?;
    let sig = arg(args, "--tx").ok_or("--tx SIG")?;
    let w4: Pubkey = arg(args, "--copy")
        .unwrap_or("H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg".into())
        .parse()
        .map_err(|_| "--copy")?;
    let user: Pubkey = arg(args, "--user")
        .unwrap_or("4g49xGbgHZk3QYR1o6QSfDUbHmJZFwN6iDp6Vco1skff".into())
        .parse()
        .map_err(|_| "--user")?;
    let sol: f64 = arg(args, "--sol")
        .unwrap_or("0.02".into())
        .parse()
        .map_err(|_| "--sol")?;
    let mut anchors = vec![c::WSOL_MINT];
    for f in args_all(args, "--float") {
        anchors.push(f.parse().map_err(|_| "--float MINT")?);
    }
    // the buyback fee recipient index the engine would rotate to (0-7), and
    // whether the sell closes the coin account (the engine's first sells do)
    let buyback: usize = arg(args, "--buyback")
        .unwrap_or("0".into())
        .parse()
        .map_err(|_| "--buyback N")?;
    let close_coin = args.iter().any(|a| a == "--close");
    let mut rpc = Rpc::new(&url);
    load_pump_alt(&rpc);
    let tx = TxLite::from_rpc_json(&rpc.transaction(&sig)?)?;
    let seen = detect::read(&tx, &w4, &|_| None);
    let t = seen
        .into_iter()
        .find_map(|s| match s {
            Seen::Buy(t) => Some(*t),
            _ => None,
        })
        .ok_or(
            "no buy of a coin priced in another token by the copied wallet in that transaction",
        )?;
    println!(
        "its buy: {} quote {} input {} amount {} valued {:?} SOL, route {}",
        t.mint,
        t.quote_mint,
        t.input_mint,
        t.input_amount,
        t.sol_value.map(|v| v as f64 / 1e9),
        t.route
            .as_ref()
            .map_or("direct curve".into(), |r| format!("{} hops", r.hops.len()))
    );
    let plan = route::plan(&t, &anchors, &mut rpc).map_err(|e| e.to_string())?;
    println!(
        "our route ({}): {:?}",
        plan.how,
        plan.route
            .mints()
            .iter()
            .map(|m| m.to_string()[..8].to_string())
            .collect::<Vec<_>>()
    );
    let amount_in = if plan.anchor == c::WSOL_MINT {
        (sol * 1e9) as u64
    } else {
        match (t.sol_value, plan.anchor == t.input_mint) {
            (Some(v), true) => (t.input_amount as f64 * sol * 1e9 / v as f64) as u64,
            // no oracle here: its buy is read as its 1.5 SOL tier
            (None, true) => (t.input_amount as f64 * sol / 1.5) as u64,
            _ => return Err("a float anchor needs its own buy from the same float".into()),
        }
    };
    let fees = Fees {
        cu_limit: 400_000,
        cu_price: 1,
        tip: None,
    };
    let coin_ata = pda::associated_token_address(&user, &t.mint, &t.coin_program);
    let buy = txb::buy_ixs(
        &user,
        &plan.route,
        &plan.anchor_program,
        &t.coin_program,
        amount_in,
        1,
        &fees,
        buyback,
    );
    let (bytes, _) = txb::sign(&user, &buy, &[0; 32], |_| [0; 64]).map_err(|e| e.to_string())?;
    println!(
        "buy transaction: {} bytes (buyback index {buyback}, sell closes the coin account: {close_coin})",
        bytes.len()
    );
    let v = rpc.simulate(&bytes, &[coin_ata])?;
    let tokens = v["accounts"][0]["data"][0]
        .as_str()
        .map(|s| {
            token_amount(
                &base64::Engine::decode(&base64::engine::general_purpose::STANDARD, s)
                    .unwrap_or_default(),
            )
        })
        .unwrap_or(0);
    println!(
        "buy: err {} units {} tokens {}",
        v["err"], v["unitsConsumed"], tokens
    );
    if !v["err"].is_null() || tokens == 0 {
        for l in v["logs"]
            .as_array()
            .into_iter()
            .flatten()
            .rev()
            .take(12)
            .collect::<Vec<_>>()
            .into_iter()
            .rev()
        {
            println!("   {}", l.as_str().unwrap_or(""));
        }
        return Err("the buy does not simulate".into());
    }
    // buy then sell back in one transaction (one budget): all of it when
    // the coin account is closed after (as the engine's first sells do),
    // else 98%
    let sell = txb::sell_ixs(
        &user,
        &plan.route.reversed(),
        &plan.anchor_program,
        &t.coin_program,
        if close_coin {
            tokens
        } else {
            tokens * 98 / 100
        },
        1,
        close_coin,
        &fees,
        buyback,
    );
    let mut both = buy.clone();
    both.extend(sell.into_iter().skip(2));
    let watch = if plan.anchor == c::WSOL_MINT {
        user
    } else {
        pda::associated_token_address(&user, &plan.anchor, &plan.anchor_program)
    };
    match txb::sign(&user, &both, &[0; 32], |_| [0; 64]) {
        Err(e) => println!("round trip: does not fit one transaction ({e}); the buy simulated"),
        Ok((bytes, _)) => {
            let before = if plan.anchor == c::WSOL_MINT {
                rpc.balance(&user)?
            } else {
                rpc.token_balance(&user, &plan.anchor, &plan.anchor_program)?
            };
            let v = rpc.simulate(&bytes, &[watch])?;
            let after = if plan.anchor == c::WSOL_MINT {
                v["accounts"][0]["lamports"].as_u64().unwrap_or(0)
            } else {
                v["accounts"][0]["data"][0]
                    .as_str()
                    .map(|s| {
                        token_amount(
                            &base64::Engine::decode(&base64::engine::general_purpose::STANDARD, s)
                                .unwrap_or_default(),
                        )
                    })
                    .unwrap_or(0)
            };
            println!(
                "round trip ({} bytes): err {} units {} anchor {} -> {} ({:+.2}% of the stake)",
                bytes.len(),
                v["err"],
                v["unitsConsumed"],
                before,
                after,
                (after as f64 - before as f64) / amount_in as f64 * 100.0
            );
            if !v["err"].is_null() {
                for l in v["logs"]
                    .as_array()
                    .into_iter()
                    .flatten()
                    .rev()
                    .take(12)
                    .collect::<Vec<_>>()
                    .into_iter()
                    .rev()
                {
                    println!("   {}", l.as_str().unwrap_or(""));
                }
            }
        }
    }
    Ok(())
}

/// `simulate-sol --rpc URL --mint MINT --user WALLET [--sol 0.1]`: the ladder
/// flip's buy on a SOL-priced curve (`txb::sol_buy_ixs`), then the buy and
/// the sell of every token back with the coin account closed, in one
/// transaction, simulated on mainnet (nothing sent; WALLET's signature not
/// checked). 2026-11-18: the long bot had never traded a SOL-priced curve.
fn simulate_sol(args: &[String]) -> Result<(), String> {
    let url = arg(args, "--rpc").ok_or("--rpc URL")?;
    let mint: Pubkey = arg(args, "--mint").ok_or("--mint MINT")?.parse().map_err(|_| "--mint")?;
    let user: Pubkey = arg(args, "--user").ok_or("--user WALLET")?.parse().map_err(|_| "--user")?;
    let sol: f64 = arg(args, "--sol").unwrap_or("0.1".into()).parse().map_err(|_| "--sol")?;
    let lamports = (sol * 1e9) as u64;
    let rpc = Rpc::new(&url);
    let acc = rpc.accounts(&[mint])?;
    let coin_program = acc
        .first()
        .and_then(|a| a.as_ref())
        .map(|a| a.owner)
        .ok_or("the mint account is not there")?;
    let fees = Fees { cu_limit: 300_000, cu_price: 1, tip: None };
    let coin_ata = pda::associated_token_address(&user, &mint, &coin_program);
    let buy = txb::sol_buy_ixs(&user, &mint, &coin_program, lamports, 1, &fees);
    let (bytes, _) = txb::sign(&user, &buy, &[0; 32], |_| [0; 64]).map_err(|e| e.to_string())?;
    let v = rpc.simulate(&bytes, &[coin_ata])?;
    let tokens = v["accounts"][0]["data"][0]
        .as_str()
        .map(|s| token_amount(&base64::Engine::decode(&base64::engine::general_purpose::STANDARD, s).unwrap_or_default()))
        .unwrap_or(0);
    println!("buy ({} bytes): err {} units {} tokens {}", bytes.len(), v["err"], v["unitsConsumed"], tokens);
    let logs = |v: &serde_json::Value| {
        for l in v["logs"].as_array().into_iter().flatten().rev().take(12).collect::<Vec<_>>().into_iter().rev() {
            println!("   {}", l.as_str().unwrap_or(""));
        }
    };
    if !v["err"].is_null() || tokens == 0 {
        logs(&v);
        return Err("the buy does not simulate".into());
    }
    let sell = txb::sol_sell_ixs(&user, &mint, &coin_program, tokens, 1, &fees, true);
    let mut both = buy.clone();
    both.extend(sell.into_iter().skip(2));
    let (bytes, _) = txb::sign(&user, &both, &[0; 32], |_| [0; 64]).map_err(|e| e.to_string())?;
    let before = rpc.balance(&user)?;
    let v = rpc.simulate(&bytes, &[user])?;
    let after = v["accounts"][0]["lamports"].as_u64().unwrap_or(0);
    println!(
        "round trip ({} bytes): err {} units {} SOL {} -> {} ({:+.2}% of the stake)",
        bytes.len(),
        v["err"],
        v["unitsConsumed"],
        before,
        after,
        (after as f64 - before as f64) / lamports as f64 * 100.0
    );
    if !v["err"].is_null() {
        logs(&v);
        return Err("the round trip does not simulate".into());
    }
    Ok(())
}

/// `simulate-sell --rpc URL --mint MINT --quote QUOTE --user HOLDER [--float WBTC]
/// [--graduated] [--buyback N] [--close]`: the sell the engine would send for
/// a coin priced in QUOTE, from HOLDER's whole balance, along
/// coin -> quote (the curve, or the coin's PumpSwap pool with `--graduated`)
/// -> the anchor's pool, simulated on mainnet (nothing sent, HOLDER's
/// signature not checked). 2026-10-28: the engine's pool sell after a
/// graduation had never run; the hot bot lost 0.57 SOL on exactly that.
fn simulate_sell(args: &[String]) -> Result<(), String> {
    let url = arg(args, "--rpc").ok_or("--rpc URL")?;
    let mint: Pubkey = arg(args, "--mint")
        .ok_or("--mint")?
        .parse()
        .map_err(|_| "--mint")?;
    let quote: Pubkey = arg(args, "--quote")
        .ok_or("--quote")?
        .parse()
        .map_err(|_| "--quote")?;
    let user: Pubkey = arg(args, "--user")
        .ok_or("--user HOLDER")?
        .parse()
        .map_err(|_| "--user")?;
    let graduated = args.iter().any(|a| a == "--graduated");
    let close_coin = args.iter().any(|a| a == "--close");
    let buyback: usize = arg(args, "--buyback")
        .unwrap_or("0".into())
        .parse()
        .map_err(|_| "--buyback N")?;
    let mut anchors = vec![c::WSOL_MINT];
    for f in args_all(args, "--float") {
        anchors.push(f.parse().map_err(|_| "--float MINT")?);
    }
    let mut rpc = Rpc::new(&url);
    load_pump_alt(&rpc);
    let coin_program = route::Chain::mint_program(&mut rpc, &mint).ok_or("coin program")?;
    let quote_program = route::Chain::mint_program(&mut rpc, &quote).ok_or("quote program")?;
    let tokens = rpc.token_balance(&user, &mint, &coin_program)?;
    if tokens == 0 {
        return Err(format!("{user} holds none of {mint}"));
    }
    // the route the engine stores for a direct curve buy behind the quote's
    // pool (or the curve alone when the quote is an anchor), reversed; the
    // coin's hop as a pool after graduation (engine.rs send_sell)
    let curve = pump_codec::multihop::Hop::curve(&mint, &coin_program, &quote, &quote_program);
    let (anchor, mut hops) = if anchors.contains(&quote) {
        (quote, vec![curve])
    } else {
        let mut found = None;
        for a in &anchors {
            let pool = pda::canonical_pump_swap_pool(&quote, a);
            if route::Chain::pool_exists(&mut rpc, &pool) {
                let ap = route::Chain::mint_program(&mut rpc, a).ok_or("anchor program")?;
                found = Some((
                    *a,
                    pump_codec::multihop::Hop::pool(&pool, &quote, &quote_program, a, &ap),
                ));
                break;
            }
        }
        let (a, hop) = found.ok_or("no anchor's pool against the quote")?;
        (a, vec![hop, curve])
    };
    let anchor_program = route::Chain::mint_program(&mut rpc, &anchor).ok_or("anchor program")?;
    let buy_route =
        pump_codec::multihop::Route::new(anchor, hops.clone()).map_err(|e| format!("{e:?}"))?;
    let mut r = buy_route.reversed();
    if graduated {
        let pool = pda::canonical_pump_swap_pool(&mint, &quote);
        if !route::Chain::pool_exists(&mut rpc, &pool) {
            return Err(format!("no canonical pool for {mint} against {quote}"));
        }
        hops = r
            .hops
            .iter()
            .map(|h| {
                if h.venue == pump_codec::multihop::Venue::Curve && h.base_mint == mint {
                    pump_codec::multihop::Hop::pool(
                        &pool,
                        &mint,
                        &coin_program,
                        &h.quote_mint,
                        &quote_program,
                    )
                } else {
                    *h
                }
            })
            .collect();
        r = pump_codec::multihop::Route::new(r.input, hops).map_err(|e| format!("{e:?}"))?;
    }
    println!(
        "sell route ({} hops{}): {:?}; {} tokens, buyback index {buyback}, close coin account {close_coin}",
        r.hops.len(),
        if graduated { ", graduated" } else { "" },
        r.mints().iter().map(|m| m.to_string()[..8].to_string()).collect::<Vec<_>>(),
        tokens
    );
    let fees = Fees {
        cu_limit: 400_000,
        cu_price: 1,
        tip: None,
    };
    let sell = txb::sell_ixs(
        &user,
        &r,
        &anchor_program,
        &coin_program,
        tokens,
        1,
        close_coin,
        &fees,
        buyback,
    );
    let (bytes, _) = txb::sign(&user, &sell, &[0; 32], |_| [0; 64]).map_err(|e| e.to_string())?;
    let watch = if anchor == c::WSOL_MINT {
        user
    } else {
        pda::associated_token_address(&user, &anchor, &anchor_program)
    };
    let before = if anchor == c::WSOL_MINT {
        rpc.balance(&user)?
    } else {
        rpc.token_balance(&user, &anchor, &anchor_program)?
    };
    let v = rpc.simulate(&bytes, &[watch])?;
    let after = if anchor == c::WSOL_MINT {
        v["accounts"][0]["lamports"].as_u64().unwrap_or(0)
    } else {
        v["accounts"][0]["data"][0]
            .as_str()
            .map(|s| {
                token_amount(
                    &base64::Engine::decode(&base64::engine::general_purpose::STANDARD, s)
                        .unwrap_or_default(),
                )
            })
            .unwrap_or(0)
    };
    println!(
        "sell ({} bytes): err {} units {} anchor {} -> {} ({:+})",
        bytes.len(),
        v["err"],
        v["unitsConsumed"],
        before,
        after,
        after as i128 - before as i128
    );
    if !v["err"].is_null() {
        for l in v["logs"]
            .as_array()
            .into_iter()
            .flatten()
            .rev()
            .take(14)
            .collect::<Vec<_>>()
            .into_iter()
            .rev()
        {
            println!("   {}", l.as_str().unwrap_or(""));
        }
        return Err("the sell does not simulate".into());
    }
    Ok(())
}

fn load_cfg(args: &[String]) -> Result<LongCfg, String> {
    let p = arg(args, "--config").unwrap_or("/etc/rugsnipe/long.toml".into());
    let text = std::fs::read_to_string(&p).map_err(|e| format!("{p}: {e}"))?;
    LongCfg::from_toml_str(&text)
}

fn load_hot(cfg: &LongCfg) -> Result<rugsnipe_core::config::Config, String> {
    let text =
        std::fs::read_to_string(&cfg.hot_config).map_err(|e| format!("{}: {e}", cfg.hot_config))?;
    rugsnipe_core::config::Config::from_toml_str(&text)
        .map_err(|e| format!("{}: {e}", cfg.hot_config))
}

fn rpc_of(cfg: &LongCfg, k: &rugsnipe_tx::senders::ApiKeys) -> Result<Rpc, String> {
    if cfg.rpc_url.is_empty() {
        return Err("long.toml: rpc_url is empty (a URL or cred:NAME)".into());
    }
    Ok(Rpc::new(&keys::resolve_url(k, &cfg.rpc_url)?))
}

/// pump's lookup table for v0 transactions (a 3-hop route needs it), read
/// from the chain once; without it a 3-hop route cannot be sent.
fn load_pump_alt(rpc: &Rpc) {
    for i in 0..3 {
        match rpc.accounts(&[c::PUMP_MAINNET_ALT]) {
            Ok(a) => {
                match a.first().cloned().flatten().and_then(|a| txb::parse_lookup_table(c::PUMP_MAINNET_ALT, &a.data)) {
                    Some(t) => {
                        println!("long lookup table {}: {} addresses", &c::PUMP_MAINNET_ALT.to_string()[..8], t.addresses.len());
                        txb::set_lookup_table(t);
                    }
                    None => eprintln!("long: pump's lookup table unreadable: 3-hop routes cannot be sent"),
                }
                return;
            }
            Err(e) if i == 2 => eprintln!("long: pump's lookup table not read ({e}): 3-hop routes cannot be sent"),
            Err(_) => std::thread::sleep(Duration::from_secs(1)),
        }
    }
}

fn run(args: &[String]) -> Result<(), String> {
    let cfg = load_cfg(args)?;
    let hot = load_hot(&cfg)?;
    let k = keys::api_keys(&cfg.api_keys)?;
    let rpc = rpc_of(&cfg, &k)?;
    load_pump_alt(&rpc);
    // the wallet: required for real trading; paper uses it (if present) to
    // see our own transactions, which it never sends
    let signer = match keys::wallet(&cfg.wallet_file) {
        Ok(s) => Some(s),
        Err(e) if cfg.mode == Mode::On => {
            return Err(format!("mode on needs the long wallet: {e}"))
        }
        Err(e) => {
            eprintln!("long: no wallet ({e}): paper only");
            None
        }
    };
    let me = signer.as_ref().map(|s| s.pubkey()).unwrap_or_default();
    let (out_buy, out_sell) = if cfg.mode == Mode::On {
        (
            Some(Out::build(&hot, &k, &cfg.buy_senders)?),
            Some(Out::build(&hot, &k, &cfg.sell_senders)?),
        )
    } else {
        (None, None)
    };
    if !hot.feeds.grpc.enabled || hot.feeds.grpc.url.is_empty() {
        return Err(format!("{}: [feeds] grpc is not enabled", cfg.hot_config));
    }
    let url = keys::resolve_url(&k, &hot.feeds.grpc.url)?;
    let x_token = if hot.feeds.grpc.x_token.is_empty() {
        None
    } else {
        Some(
            k.get(&hot.feeds.grpc.x_token)
                .ok_or_else(|| {
                    format!(
                        "feeds.grpc.x_token {:?} not in the api-keys file",
                        hot.feeds.grpc.x_token
                    )
                })?
                .to_string(),
        )
    };
    println!(
        "long start: mode {:?} wallet {} copy {} min_sol {} stake {} SOL tp {}x{} stop {}x hold {}s sell_pressure {:?} stall {}s max_open {} sol coins {} floats {:?} buy senders {:?} sell senders {:?} feed {}",
        cfg.mode,
        me,
        cfg.copy_wallet,
        cfg.min_sol,
        cfg.stake_sol,
        cfg.take_profit,
        tp_fast_text(&cfg.tp_fast),
        cfg.stop,
        cfg.max_hold_s,
        cfg.sell_pressure,
        cfg.stall_s,
        cfg.max_open,
        if !cfg.copy_sol_coins {
            "not copied".to_string()
        } else if cfg.sol_exits {
            format!(
                "copied (their exits: tp {}x hold {}s sell_pressure {:?} stall {}s)",
                cfg.sol_take_profit, cfg.sol_max_hold_s, cfg.sol_sell_pressure, cfg.sol_stall_s
            )
        } else {
            "copied".to_string()
        },
        cfg.floats,
        out_buy.as_ref().map(|o| o.labels()).unwrap_or_default(),
        out_sell.as_ref().map(|o| o.labels()).unwrap_or_default(),
        keys::redact(&url)
    );
    if cfg.dip_drop > 0.0 {
        println!(
            "long dip: {} at {:.2}x its price within {}s, stake {} SOL, tp {}x our fill, hold {}s, pays with {}",
            if cfg.dip_stake_sol > 0.0 { "leg 2 (the copy buys at once as leg 1)" } else { "the only entry (no copy at once)" },
            1.0 - cfg.dip_drop,
            cfg.dip_within_s,
            if cfg.dip_stake_sol > 0.0 { cfg.dip_stake_sol } else { cfg.stake_sol },
            cfg.dip_take_profit,
            cfg.dip_max_hold_s,
            if cfg.dip_float_only { "floats only" } else { "wSOL or floats" }
        );
    }
    let oracle = Oracle::default();
    // one fetch shared by the units on this wallet (Nov 24: seven asking alone drew HTTP 429)
    let shared = |d: &str| std::path::PathBuf::from(d).join(rugsnipe_long::oracle::SHARED_FILE);
    oracle.spawn(
        &cfg.price_api,
        cfg.float_pks(),
        Duration::from_secs(20),
        Some(shared(&cfg.state_dir)),
        cfg.other_state_dirs.iter().map(|d| shared(d)).collect(),
    );
    let copy = cfg.copy_pk();
    // real mode: the blockhash is kept fresh off the send path
    let bh = rugsnipe_long::chain::Blockhashes::default();
    if cfg.mode == Mode::On {
        bh.spawn(
            &keys::resolve_url(&k, &cfg.rpc_url)?,
            Duration::from_secs(3),
        );
    }
    let mut eng = Engine::new(cfg, me, signer, rpc, oracle, out_buy, out_sell)?;
    eng.set_blockhashes(bh);
    let (tx, rx) = std::sync::mpsc::channel();
    let h = feed::spawn(
        feed::FeedCfg {
            url,
            x_token,
            copied: copy,
            more: vec![],
            ours: (me != Pubkey::default()).then_some(me),
            pump: eng.cfg.ladder.enabled,
        },
        tx,
    );
    eng.set_feed(h);
    eng.run(rx);
    Ok(())
}

/// `+0200` (from `date +%z`) as seconds.
fn tz_offset(args: &[String]) -> i64 {
    let z = arg(args, "--tz").unwrap_or_default();
    let (sign, d) = match z.as_bytes().first() {
        Some(b'-') => (-1, &z[1..]),
        Some(b'+') => (1, &z[1..]),
        _ => (1, z.as_str()),
    };
    let h: i64 = d.get(..2).and_then(|x| x.parse().ok()).unwrap_or(0);
    let m: i64 = d.get(2..4).and_then(|x| x.parse().ok()).unwrap_or(0);
    sign * (h * 3600 + m * 60)
}

fn hhmm(ms: u64, off: i64) -> String {
    let s = (ms / 1000) as i64 + off;
    let d = s.rem_euclid(86_400);
    format!("{:02}:{:02}:{:02}", d / 3600, d % 3600 / 60, d % 60)
}

fn status(args: &[String]) -> Result<(), String> {
    let cfg = load_cfg(args)?;
    let off = tz_offset(args);
    let last: usize = arg(args, "--last")
        .and_then(|x| x.parse().ok())
        .unwrap_or(15);
    let dir = std::path::Path::new(&cfg.state_dir);
    let book = Book::load(&dir.join("positions.json"))?;
    let now = now_ms();
    let wallet = keys::wallet(&cfg.wallet_file).ok().map(|w| w.pubkey());
    println!(
        "== long copy (rugsnipe-long, docs/20): mode {:?}, wallet {}, copying {} buys of {}+ SOL, {} SOL each, tp {}x{} stop {}x {}s, max_open {}{}",
        cfg.mode,
        wallet.map_or("none (paper only)".into(), |w| w.to_string()),
        &cfg.copy_wallet[..8],
        cfg.min_sol,
        cfg.stake_sol,
        cfg.take_profit,
        tp_fast_text(&cfg.tp_fast),
        cfg.stop,
        cfg.max_hold_s,
        cfg.max_open,
        if dir.join("KILL").exists() { "  KILL: no new buys" } else { "" }
    );
    // the split (Nov 19): leg 1 = the copy, leg 2 = the dip leg on the same buy of its
    let split = cfg.dip_drop > 0.0 && cfg.dip_stake_sol > 0.0;
    if cfg.dip_drop > 0.0 {
        println!(
            "   {}dip entry: {} SOL at or under {:.2}x its price within {} s, tp {}x our fill, {} s, {}{}",
            if split { "leg 1 = the copy above; leg 2 = the " } else { "" },
            if split { cfg.dip_stake_sol } else { cfg.stake_sol },
            1.0 - cfg.dip_drop,
            cfg.dip_within_s,
            cfg.dip_take_profit,
            cfg.dip_max_hold_s,
            if cfg.dip_float_only { "floats only" } else { "wSOL or floats" },
            if split { " (pct1 = leg 1, pct2 = leg 2, each on its own stake)" } else { "" }
        );
    }
    // --chain: the wallet, and per closed trade the copied wallet's own result on the coin and SOL in dollars
    let mut chain_rpc: Option<Rpc> = None;
    let oracle = Oracle::default();
    let mut sol_usd: Option<f64> = None;
    if args.iter().any(|a| a == "--chain") {
        // also the quote tokens of the trades shown: the copied wallet may be
        // paid in them (TAB16RxX sells a coin into its quote token)
        let mut shown: Vec<rugsnipe_long::pos::Position> =
            std::fs::read_to_string(dir.join("closed.jsonl"))
                .unwrap_or_default()
                .lines()
                .filter_map(|l| serde_json::from_str(l).ok())
                .collect();
        shown.sort_by_key(|p| std::cmp::Reverse(p.closed_ms));
        let mut ids: Vec<String> = std::iter::once(c::WSOL_MINT.to_string())
            .chain(cfg.floats.iter().cloned())
            .collect();
        for p in shown.iter().take(last) {
            if !ids.contains(&p.quote_mint) && ids.len() < 45 {
                ids.push(p.quote_mint.clone());
            }
        }
        if let Ok((200, body)) = rugsnipe_tx::rpc::HttpGet::new(Duration::from_secs(10), 1 << 20)
            .get(&format!("{}?ids={}", cfg.price_api, ids.join(",")))
        {
            if let Ok(v) = serde_json::from_str::<serde_json::Value>(&body) {
                oracle.apply(&v);
                sol_usd = v[c::WSOL_MINT.to_string()]["usdPrice"].as_f64();
            }
        }
        if let Ok(k) = keys::api_keys(&cfg.api_keys) {
            if let Ok(mut rpc) = rpc_of(&cfg, &k) {
                if let Some(w) = wallet {
                    let b = rpc
                        .balance(&w)
                        .map(|b| format!("{:.4}", b as f64 / 1e9))
                        .unwrap_or("?".into());
                    let mut fl = vec![];
                    for f in cfg.float_pks() {
                        let prog =
                            route::Chain::mint_program(&mut rpc, &f).unwrap_or(c::SPL_TOKEN_PROGRAM_ID);
                        let a = rpc.token_balance(&w, &f, &prog).unwrap_or(0);
                        let d = rpc.decimals(&f).unwrap_or(0);
                        // its SOL value at the price API's rate
                        let v = oracle
                            .last_known(&f)
                            .map_or(String::new(), |p| format!(" ({:.3} SOL)", a as f64 * p / 1e9));
                        fl.push(format!(
                            "{} {:.8}{v}",
                            &f.to_string()[..8],
                            a as f64 / 10f64.powi(d as i32)
                        ));
                    }
                    println!(
                        "   wallet {b} SOL  floats: {}{}",
                        if fl.is_empty() {
                            "none".into()
                        } else {
                            fl.join(", ")
                        },
                        sol_usd.map_or(String::new(), |u| format!("  (SOL ${u:.2})"))
                    );
                }
                chain_rpc = Some(rpc);
            }
        }
    }
    let usd = |lamports: f64| sol_usd.map_or(String::new(), |u| format!(" (${:+.2})", lamports / 1e9 * u));
    let day = now / 86_400_000;
    for paper in [true, false] {
        let c: Vec<_> = book
            .positions
            .iter()
            .filter(|p| {
                p.paper == paper && p.state == State::Closed && p.closed_ms / 86_400_000 == day
            })
            .collect();
        if c.is_empty() && paper != (cfg.mode != Mode::On) {
            continue;
        }
        println!(
            "   today (the UTC day) {}: {} closed, {} won, net {:+.4} SOL{}; {} open; {} buys failed",
            if paper { "paper" } else { "REAL" },
            c.len(),
            c.iter().filter(|p| p.net_lamports > 0).count(),
            c.iter().map(|p| p.net_lamports).sum::<i64>() as f64 / 1e9,
            usd(c.iter().map(|p| p.net_lamports).sum::<i64>() as f64),
            book.positions
                .iter()
                .filter(|p| p.paper == paper && p.live())
                .count(),
            book.positions
                .iter()
                .filter(|p| p.paper == paper
                    && p.state == State::Failed
                    && p.closed_ms / 86_400_000 == day)
                .count()
        );
        if split {
            for dip in [false, true] {
                let l: Vec<_> = c.iter().filter(|p| p.is_dip() == dip).collect();
                let net: i64 = l.iter().map(|p| p.net_lamports).sum();
                let stake: u64 = l.iter().map(|p| p.stake_lamports).sum();
                println!(
                    "     leg {}: {} closed, {} won, net {:+.4} SOL ({:+.1}% of its stakes)",
                    if dip { 2 } else { 1 },
                    l.len(),
                    l.iter().filter(|p| p.net_lamports > 0).count(),
                    net as f64 / 1e9,
                    net as f64 / stake.max(1) as f64 * 100.0
                );
            }
        }
    }
    let open: Vec<_> = book.positions.iter().filter(|p| p.live()).collect();
    if !open.is_empty() {
        println!("   open now:");
        // the leg column only while the unit runs the split
        let lg = |x: &str| if split { format!("{x:3}  ") } else { String::new() };
        println!(
            "     {:>4}  {}{:5}  {:8}  {:8}  {:>7}  {:11}  {:8}  {:>6}  {:>6}  {:>6}",
            "#", lg("leg"), "side", "bought", "coin", "its SOL", "route", "state", "price", "peak", "held"
        );
        for p in open {
            println!(
                "     {:>4}  {}{:5}  {:8}  {:8}  {:>7.3}  {:11}  {:8}  {:>5.2}x  {:>5.2}x  {:>5}s",
                p.id,
                lg(if p.is_dip() { "2" } else { "1" }),
                if p.paper { "paper" } else { "REAL" },
                hhmm(p.seen_ms, off),
                &p.mint[..8],
                p.its_lamports as f64 / 1e9,
                p.how,
                format!("{:?}", p.state).to_lowercase(),
                p.price(),
                p.peak,
                now.saturating_sub(p.seen_ms) / 1000
            );
        }
    }
    // the closed ones, newest first (closed.jsonl keeps them all)
    let text = std::fs::read_to_string(dir.join("closed.jsonl")).unwrap_or_default();
    let mut closed: Vec<rugsnipe_long::pos::Position> = text
        .lines()
        .filter_map(|l| serde_json::from_str(l).ok())
        .collect();
    closed.sort_by_key(|p| std::cmp::Reverse(p.closed_ms));
    if !closed.is_empty() {
        // the copied wallet's own trip on each coin (cached once it has sold everything)
        let its_path = dir.join("its2.json");   // Nov 23: its.json kept results read from the last 25 signatures only
        let mut its_cache: std::collections::HashMap<String, rugsnipe_long::its::ItsTrip> =
            std::fs::read_to_string(&its_path)
                .ok()
                .and_then(|t| serde_json::from_str(&t).ok())
                .unwrap_or_default();
        let copied: Option<Pubkey> = cfg.copy_wallet.parse().ok();
        let mut its_err: Option<String> = None;
        let mut its_of = |p: &rugsnipe_long::pos::Position| -> Option<rugsnipe_long::its::ItsTrip> {
            if let Some(t) = its_cache.get(&p.mint) {
                return Some(t.clone());
            }
            let rpc = chain_rpc.as_ref()?;
            copied?;
            // its token account for the coin, from its buy (it does not use the ATA)
            let acct: Pubkey = match rpc.transaction(&p.its_sig) {
                Ok(t) => match rugsnipe_long::its::token_account(&t, &cfg.copy_wallet, &p.mint)
                    .and_then(|a| a.parse().ok())
                {
                    Some(a) => a,
                    None => {
                        its_err.get_or_insert(format!("{}: no token account in its buy", &p.mint[..8]));
                        return None;
                    }
                },
                Err(e) => {
                    its_err.get_or_insert(format!("{}: its buy: {e}", &p.mint[..8]));
                    return None;
                }
            };
            // its account's history from its buy on (Nov 23: the last 25 missed a first buy behind dust transfers)
            let sigs = match rpc.recent_signatures(&acct, 1000) {
                Ok(s) => match rugsnipe_long::its::trip_signatures(&s, &p.its_sig, 200) {
                    Some(s) => s,
                    None => {
                        its_err.get_or_insert(format!("{}: its buy not in its account's last 1,000", &p.mint[..8]));
                        return None;
                    }
                },
                Err(e) => {
                    its_err.get_or_insert(format!("{}: {e}", &p.mint[..8]));
                    return None;
                }
            };
            let mut txs: Vec<serde_json::Value> = vec![];
            for s in &sigs {
                match rpc.transaction(s) {
                    Ok(t) => txs.push(t),
                    Err(e) => {
                        its_err.get_or_insert(format!("{}: {e}", &p.mint[..8]));
                    }
                }
            }
            let price = |m: &str| m.parse::<Pubkey>().ok().and_then(|m| oracle.lamports_per_unit(&m));
            let t = rugsnipe_long::its::trip(&txs, &cfg.copy_wallet, &p.mint, &price);
            if !t.holding && t.spent > 0 && !t.unpriced {
                its_cache.insert(p.mint.clone(), t.clone());
            }
            (t.spent > 0).then_some(t)
        };
        if split {
            // one row per buy of its: leg 1 (the copy) and leg 2 (the dip) side by side, each on its own stake
            let mut rows: Vec<(u64, String)> = vec![];
            for p in &closed {
                if !rows.iter().any(|(_, s)| *s == p.its_sig) {
                    rows.push((p.closed_ms, p.its_sig.clone()));
                }
            }
            let leg = |sig: &str, dip: bool| -> (Option<&rugsnipe_long::pos::Position>, bool) {
                let c = closed.iter().find(|p| p.its_sig == sig && p.is_dip() == dip);
                let live = book.positions.iter().any(|p| p.its_sig == sig && p.is_dip() == dip && p.live());
                (c, live)
            };
            let cell = |l: (Option<&rugsnipe_long::pos::Position>, bool)| -> (String, String, String, String) {
                match l {
                    (Some(p), _) => (
                        p.reason.map_or("?", |r| r.name()).to_string(),
                        format!("{}s", p.closed_ms.saturating_sub(p.seen_ms) / 1000),
                        format!("{:+.1}%", p.net_lamports as f64 / p.stake_lamports.max(1) as f64 * 100.0),
                        format!("{:+.4}", p.net_lamports as f64 / 1e9),
                    ),
                    (None, true) => ("open".into(), String::new(), String::new(), String::new()),
                    (None, false) => ("-".into(), String::new(), String::new(), String::new()),
                }
            };
            println!("   last {} trades, newest first (leg 1 = the copy, leg 2 = the dip; pct = net over that leg's stake):", last.min(rows.len()));
            println!(
                "     {:>4}  {:5}  {:8}  {:8}  {:>7}  {:11}  {:11}  {:>6}  {:>7}  {:>8}  {:11}  {:>6}  {:>7}  {:>8}  {:>8}  {:>8}",
                "#", "side", "bought", "coin", "its SOL", "route", "exit1", "held1", "pct1", "net1", "exit2", "held2", "pct2", "net2", "its pct", "it sold"
            );
            for (_, sig) in rows.iter().take(last) {
                let (l1, l2) = (leg(sig, false), leg(sig, true));
                let p = l1.0.or(l2.0).expect("a closed leg");
                let its = if chain_rpc.is_some() { its_of(p) } else { None };
                let (e1, h1, p1, n1) = cell(l1);
                let (e2, h2, p2, n2) = cell(l2);
                println!(
                    "     {:>4}  {:5}  {:8}  {:8}  {:>7.3}  {:11}  {:11}  {:>6}  {:>7}  {:>8}  {:11}  {:>6}  {:>7}  {:>8}  {:>8}  {:>8}",
                    p.id,
                    if p.paper { "paper" } else { "REAL" },
                    hhmm(p.seen_ms, off),
                    &p.mint[..8],
                    p.its_lamports as f64 / 1e9,
                    p.how,
                    e1, h1, p1, n1, e2, h2, p2, n2,
                    its.as_ref()
                        .and_then(|t| t.pct())
                        .map_or(String::new(), |x| format!("{x:+.1}%{}", if its.as_ref().is_some_and(|t| t.unpriced) { "?" } else { "" })),
                    its.as_ref().map_or(String::new(), |t| match (t.sold_after_s, t.holding) {
                        (Some(s), _) => format!("{s}s"),
                        (None, true) => "holding".into(),
                        (None, false) => "?".into(),
                    })
                );
            }
            for dip in [false, true] {
                let l: Vec<_> = closed.iter().filter(|p| !p.paper && p.is_dip() == dip).collect();
                let net: i64 = l.iter().map(|p| p.net_lamports).sum();
                let stake: u64 = l.iter().map(|p| p.stake_lamports).sum();
                if !l.is_empty() {
                    println!(
                        "   leg {} real, all: {} closed, {} won, {:+.4} SOL, {:+.1}% a trade on average",
                        if dip { 2 } else { 1 },
                        l.len(),
                        l.iter().filter(|p| p.net_lamports > 0).count(),
                        net as f64 / 1e9,
                        net as f64 / stake.max(1) as f64 * 100.0
                    );
                }
            }
        } else {
        println!("   last {} closed, newest first:", last.min(closed.iter().filter(|p| !p.is_dip()).count()));
        println!(
            "     {:>4}  {:5}  {:8}  {:8}  {:>7}  {:11}  {:11}  {:>6}  {:>6}  {:>8}  {:>7}  {:>9}  {:>8}  {:>8}",
            "#",
            "side",
            "bought",
            "coin",
            "its SOL",
            "route",
            "exit",
            "peak",
            "held",
            "net SOL",
            "pct",
            "net $",
            "its pct",
            "it sold"
        );
        // the split's dip legs (Nov 19-20) are not rows of this table; their SOL stays in the totals below
        for p in closed.iter().filter(|p| !p.is_dip()).take(last) {
            let its = if chain_rpc.is_some() { its_of(p) } else { None };
            println!(
                "     {:>4}  {:5}  {:8}  {:8}  {:>7.3}  {:11}  {:11}  {:>5.2}x  {:>5}s  {:>+8.4}  {:>+6.1}%  {:>9}  {:>8}  {:>8}",
                p.id,
                if p.paper { "paper" } else { "REAL" },
                hhmm(p.seen_ms, off),
                &p.mint[..8],
                p.its_lamports as f64 / 1e9,
                p.how,
                p.reason.map_or("?", |r| r.name()),
                p.peak,
                p.closed_ms.saturating_sub(p.seen_ms) / 1000,
                p.net_lamports as f64 / 1e9,
                p.net_lamports as f64 / p.stake_lamports.max(1) as f64 * 100.0,
                sol_usd.map_or(String::new(), |u| format!("{:+.2}", p.net_lamports as f64 / 1e9 * u)),
                its.as_ref()
                    .and_then(|t| t.pct())
                    .map_or(String::new(), |x| format!("{x:+.1}%{}", if its.as_ref().is_some_and(|t| t.unpriced) { "?" } else { "" })),
                its.as_ref().map_or(String::new(), |t| match (t.sold_after_s, t.holding) {
                    (Some(s), _) => format!("{s}s"),
                    (None, true) => "holding".into(),
                    (None, false) => "?".into(),
                })
            );
        }
        }
        drop(its_of);
        if let Some(e) = its_err {
            println!("   (its own result incomplete: {e})");
        }
        if chain_rpc.is_some() {
            if let Ok(t) = serde_json::to_string(&its_cache) {
                let _ = std::fs::write(&its_path, t);
            }
        }
        let all: i64 = closed
            .iter()
            .filter(|p| !p.paper)
            .map(|p| p.net_lamports)
            .sum();
        let pap: i64 = closed
            .iter()
            .filter(|p| p.paper)
            .map(|p| p.net_lamports)
            .sum();
        let dips: Vec<_> = closed.iter().filter(|p| !p.paper && p.is_dip()).collect();
        if !split && !dips.is_empty() {
            println!(
                "   the split's dip legs (in the totals, not the table): {} closed, {:+.4} SOL",
                dips.len(),
                dips.iter().map(|p| p.net_lamports).sum::<i64>() as f64 / 1e9
            );
        }
        println!(
            "   all closed: real {} ({:+.4} SOL{}), paper {} ({:+.4} SOL)",
            closed.iter().filter(|p| !p.paper).count(),
            all as f64 / 1e9,
            usd(all as f64),
            closed.iter().filter(|p| p.paper).count(),
            pap as f64 / 1e9
        );
    }
    // coins airdropped to the wallet and sold (`float sell`, `float book`)
    let ex = rugsnipe_long::extra::load(dir);
    if !ex.is_empty() {
        let today: Vec<_> = ex.iter().filter(|e| e.ms / 86_400_000 == day).collect();
        let sum = |v: &mut dyn Iterator<Item = i64>| v.sum::<i64>() as f64 / 1e9;
        let real_today: i64 = book
            .positions
            .iter()
            .filter(|p| !p.paper && p.state == State::Closed && p.closed_ms / 86_400_000 == day)
            .map(|p| p.net_lamports)
            .sum();
        let real_all: i64 = closed.iter().filter(|p| !p.paper).map(|p| p.net_lamports).sum();
        let ex_today = sum(&mut today.iter().map(|e| e.lamports));
        let ex_all = sum(&mut ex.iter().map(|e| e.lamports));
        println!(
            "   airdrops sold: today {} ({:+.4} SOL), all {} ({:+.4} SOL)",
            today.len(),
            ex_today,
            ex.len(),
            ex_all
        );
        println!(
            "   trades + airdrops: today {:+.4} SOL{}, all {:+.4} SOL{}",
            real_today as f64 / 1e9 + ex_today,
            usd(real_today as f64 + ex_today * 1e9),
            real_all as f64 / 1e9 + ex_all,
            usd(real_all as f64 + ex_all * 1e9)
        );
    }
    Ok(())
}

/// Jupiter swap API v1 (lite).
const JUP: &str = "https://lite-api.jup.ag/swap/v1";

/// `send TO SOL`: a system transfer from the long wallet, waited for.
fn send_sol(args: &[String]) -> Result<(), String> {
    let cfg = load_cfg(args)?;
    let k = keys::api_keys(&cfg.api_keys)?;
    let rpc = rpc_of(&cfg, &k)?;
    let signer = keys::wallet(&cfg.wallet_file)?;
    let me = signer.pubkey();
    let to: Pubkey = args.first().ok_or("send TO SOL")?.parse().map_err(|_| "TO is not an address")?;
    if args.get(1).map(String::as_str) == Some("all") {
        return send_all(&rpc, &signer, &to);
    }
    let sol: f64 = args.get(1).ok_or("send TO SOL|all")?.parse().map_err(|_| "SOL")?;
    if !(sol > 0.0 && sol <= 100.0) || to == me {
        return Err("send TO SOL: SOL in (0, 100], TO another wallet".into());
    }
    let lamports = (sol * 1e9) as u64;
    let bal = rpc.balance(&me)?;
    if bal < lamports + 100_000_000 {
        return Err(format!("balance {:.4} SOL: it would leave under 0.1 SOL", bal as f64 / 1e9));
    }
    let (bh, _) = rpc.blockhash()?;
    let ixs = [pump_codec::instructions::system_transfer(&me, &to, lamports)];
    let (tx, _) = txb::sign(&me, &ixs, &bh, |m| signer.sign(m)).map_err(|e| e.to_string())?;
    let s = rpc.send(&tx)?;
    println!("sent {sol} SOL from {} to {}: {s}", &me.to_string()[..8], to);
    for _ in 0..30 {
        std::thread::sleep(Duration::from_secs(2));
        if let Ok(st) = rpc.statuses(std::slice::from_ref(&s)) {
            match st.first() {
                Some(Some(Ok(slot))) => {
                    println!(
                        "landed in slot {slot}; ours now {:.4} SOL, theirs {:.4} SOL",
                        rpc.balance(&me).unwrap_or(0) as f64 / 1e9,
                        rpc.balance(&to).unwrap_or(0) as f64 / 1e9
                    );
                    return Ok(());
                }
                Some(Some(Err(e))) => return Err(format!("failed: {e}")),
                _ => {}
            }
        }
    }
    Err("not landed after 60 s (check the signature)".into())
}

/// `send-token MINT TO AMOUNT|all`: a token from the long wallet to TO's
/// associated account (created if missing; 2026-11-16: 1 USDT to a payee).
fn send_token(args: &[String]) -> Result<(), String> {
    let cfg = load_cfg(args)?;
    let k = keys::api_keys(&cfg.api_keys)?;
    let mut rpc = rpc_of(&cfg, &k)?;
    let signer = keys::wallet(&cfg.wallet_file)?;
    let me = signer.pubkey();
    let usage = "send-token MINT TO AMOUNT|all";
    let mint: Pubkey = args.first().ok_or(usage)?.parse().map_err(|_| "MINT is not an address")?;
    let to: Pubkey = args.get(1).ok_or(usage)?.parse().map_err(|_| "TO is not an address")?;
    if to == me {
        return Err("TO is this wallet".into());
    }
    let prog = route::Chain::mint_program(&mut rpc, &mint).ok_or("unknown mint")?;
    let dec = rpc.decimals(&mint).ok_or("the mint's decimals")?;
    let held = rpc.token_balance(&me, &mint, &prog)?;
    let amount = match args.get(2).map(String::as_str).ok_or(usage)? {
        "all" => held,
        x => {
            let v: f64 = x.parse().map_err(|_| "AMOUNT (whole tokens) or all")?;
            if !(v > 0.0) {
                return Err("AMOUNT must be positive".into());
            }
            (v * 10f64.powi(dec as i32)).round() as u64
        }
    };
    if amount == 0 || amount > held {
        return Err(format!("this wallet holds {held} raw units of {}; asked {amount}", &mint.to_string()[..8]));
    }
    let src = pda::associated_token_address(&me, &mint, &prog);
    let dst = pda::associated_token_address(&to, &mint, &prog);
    let ixs = [
        pump_codec::instructions::create_associated_token_account_idempotent(&me, &to, &mint, &prog),
        pump_codec::instructions::token_transfer_checked(&prog, &src, &mint, &dst, &me, amount, dec),
    ];
    let (bh, _) = rpc.blockhash()?;
    let (tx, _) = txb::sign(&me, &ixs, &bh, |m| signer.sign(m)).map_err(|e| e.to_string())?;
    let s = rpc.send(&tx)?;
    println!(
        "sent {} {} ({amount} raw units) from {} to {to}: {s}",
        amount as f64 / 10f64.powi(dec as i32),
        &mint.to_string()[..8],
        &me.to_string()[..8]
    );
    let slot = landed(&rpc, &s)?;
    println!(
        "landed in slot {slot}; ours now {} raw units, theirs {} raw units",
        rpc.token_balance(&me, &mint, &prog).unwrap_or(0),
        rpc.token_balance(&to, &mint, &prog).unwrap_or(0)
    );
    Ok(())
}

/// Wait up to 60 s for `s` to land.
fn landed(rpc: &Rpc, s: &str) -> Result<u64, String> {
    for _ in 0..30 {
        std::thread::sleep(Duration::from_secs(2));
        if let Ok(st) = rpc.statuses(&[s.to_string()]) {
            match st.first() {
                Some(Some(Ok(slot))) => return Ok(*slot),
                Some(Some(Err(e))) => return Err(format!("{s} failed: {e}")),
                _ => {}
            }
        }
    }
    Err(format!("{s} not landed after 60 s"))
}

/// `send TO all`: empty the wallet (a bot paused for good, 2026-11-14): close
/// its empty token accounts (their rent comes back), then send every lamport
/// but the fee. Accounts still holding tokens are listed and left; sell them
/// first (`float sell MINT all`).
fn send_all(rpc: &Rpc, signer: &rugsnipe_tx::signer::HotSigner, to: &Pubkey) -> Result<(), String> {
    let me = signer.pubkey();
    let mut empty = vec![];
    for p in [c::SPL_TOKEN_PROGRAM_ID, c::TOKEN_2022_PROGRAM_ID] {
        for (k, mint, amount) in rpc.token_accounts(&me, &p)? {
            // wrapped SOL is closed whatever it holds: its lamports come back
            if amount == 0 || mint == c::WSOL_MINT {
                empty.push((p, k));
            } else {
                println!("left: {} holds {amount} of {mint} (sell it first to send its value)", &k.to_string()[..8]);
            }
        }
    }
    for chunk in empty.chunks(10) {
        let ixs: Vec<_> = chunk
            .iter()
            .map(|(p, k)| pump_codec::instructions::token_close_account(p, k, &me, &me))
            .collect();
        let (bh, _) = rpc.blockhash()?;
        let (tx, _) = txb::sign(&me, &ixs, &bh, |m| signer.sign(m)).map_err(|e| e.to_string())?;
        // a close that fails (a Token-2022 account with withheld fees) costs
        // only its rent: the SOL is sent all the same
        match rpc.send(&tx).and_then(|s| landed(rpc, &s).map(|slot| (s, slot))) {
            Ok((s, slot)) => println!("closed {} empty token accounts: {s} (slot {slot})", chunk.len()),
            Err(e) => println!("could not close {} token accounts ({e}); going on", chunk.len()),
        }
    }
    let bal = rpc.balance(&me)?;
    if bal <= 5_000 {
        return Err(format!("balance {bal} lamports: nothing to send"));
    }
    let lamports = bal - 5_000; // one signature's fee; the account closes at 0
    let (bh, _) = rpc.blockhash()?;
    let ixs = [pump_codec::instructions::system_transfer(&me, to, lamports)];
    let (tx, _) = txb::sign(&me, &ixs, &bh, |m| signer.sign(m)).map_err(|e| e.to_string())?;
    let s = rpc.send(&tx)?;
    println!("sent {:.9} SOL (all) from {} to {to}: {s}", lamports as f64 / 1e9, &me.to_string()[..8]);
    let slot = landed(rpc, &s)?;
    println!(
        "landed in slot {slot}; ours now {:.9} SOL, theirs {:.4} SOL",
        rpc.balance(&me).unwrap_or(0) as f64 / 1e9,
        rpc.balance(to).unwrap_or(0) as f64 / 1e9
    );
    Ok(())
}

/// Book a sale outside the copy (an airdropped coin sold) in
/// `<state_dir>/extra.jsonl`: our SOL change in transaction `sig`.
fn book_extra(cfg: &LongCfg, rpc: &Rpc, me: &Pubkey, sig: &str) -> Result<String, String> {
    let mut tx = Err(String::new());
    for _ in 0..10 {
        tx = rpc.transaction(sig);
        if tx.is_ok() {
            break;
        }
        std::thread::sleep(Duration::from_secs(2));
    }
    let tx = tx?;
    if !tx["meta"]["err"].is_null() {
        return Err(format!("{sig} failed on chain"));
    }
    let mut d = rugsnipe_long::extra::sol_delta(&tx, &me.to_string()).ok_or("our wallet is not in it")?;
    // floats that came with it (holder fees paid in a float), at the price API's rate
    let o = Oracle::default();
    if let Ok(v) = rpc.rpc.get_json(&format!("{}?ids={},{}", cfg.price_api, cfg.floats.join(","), c::WSOL_MINT)) {
        o.apply(&v);
    }
    let price = |m: &str| m.parse::<Pubkey>().ok().and_then(|m| o.last_known(&m));
    let in_float = rugsnipe_long::extra::float_value(&tx, &me.to_string(), &cfg.floats, &price);
    if let Some((v, _)) = &in_float {
        d += v;
    }
    let mint = tx["meta"]["preTokenBalances"]
        .as_array()
        .into_iter()
        .flatten()
        .find(|b| b["owner"].as_str() == Some(&me.to_string()) && !cfg.floats.iter().any(|f| Some(f.as_str()) == b["mint"].as_str()))
        .and_then(|b| b["mint"].as_str())
        .map(str::to_string)
        .or(in_float.map(|f| f.1))
        .unwrap_or("?".into());
    let e = rugsnipe_long::extra::Extra {
        ms: tx["blockTime"].as_u64().unwrap_or(0) * 1000,
        sig: sig.to_string(),
        mint,
        lamports: d,
    };
    let new = rugsnipe_long::extra::append(std::path::Path::new(&cfg.state_dir), &e)?;
    Ok(format!(
        "{} {} {:+.4} SOL ({})",
        if new { "booked" } else { "already booked:" },
        &e.mint[..e.mint.len().min(8)],
        d as f64 / 1e9,
        &sig[..8]
    ))
}

fn float(args: &[String]) -> Result<(), String> {
    let cfg = load_cfg(args)?;
    let k = keys::api_keys(&cfg.api_keys)?;
    let rpc = rpc_of(&cfg, &k)?;
    let signer = keys::wallet(&cfg.wallet_file)?;
    let me = signer.pubkey();
    let (side, mint) = (
        args.first().map(String::as_str),
        args.get(1).ok_or("float buy|sell MINT ...")?,
    );
    if side == Some("book") {
        let n = book_extra(&cfg, &rpc, &me, mint)?;
        println!("{n}");
        return Ok(());
    }
    let mint: Pubkey = mint.parse().map_err(|_| "MINT")?;
    let airdrop = side == Some("sell") && !cfg.float_pks().contains(&mint);
    let mut chain = rpc;
    let prog = route::Chain::mint_program(&mut chain, &mint).ok_or("unknown mint")?;
    let (input, output, amount) = match side {
        Some("buy") => {
            let s: f64 = args
                .get(2)
                .ok_or("float buy MINT SOL")?
                .parse()
                .map_err(|_| "SOL")?;
            (c::WSOL_MINT, mint, (s * 1e9) as u64)
        }
        // bring the float to a SOL value: buy what is missing, sell the excess
        Some("level") => {
            let target: f64 = args
                .get(2)
                .ok_or("float level MINT SOL")?
                .parse()
                .map_err(|_| "SOL")?;
            if !(0.0..=100.0).contains(&target) {
                return Err("float level MINT SOL: SOL in [0, 100]".into());
            }
            let held = chain.token_balance(&me, &mint, &prog)?;
            let o = Oracle::default();
            o.apply(&chain.rpc.get_json(&format!("{}?ids={mint},{}", cfg.price_api, c::WSOL_MINT))?);
            let p = o.last_known(&mint).ok_or("no price for that mint")?;
            println!(
                "{} holds {held} units = {:.4} SOL, target {target} SOL",
                &mint.to_string()[..8],
                held as f64 * p / 1e9
            );
            match rugsnipe_long::oracle::level(held, p, target) {
                None => {
                    println!("within 5% of the target: nothing to do");
                    return Ok(());
                }
                Some((true, lamports)) => (c::WSOL_MINT, mint, lamports),
                Some((false, units)) => (mint, c::WSOL_MINT, units),
            }
        }
        Some("sell") => {
            let held = chain.token_balance(&me, &mint, &prog)?;
            let a = match args.get(2).map(String::as_str) {
                Some("all") | None => held,
                Some(x) => x
                    .parse::<u64>()
                    .map_err(|_| "AMOUNT (raw units) or all")?
                    .min(held),
            };
            (mint, c::WSOL_MINT, a)
        }
        _ => return Err("float buy MINT SOL | float sell MINT all|AMOUNT | float level MINT SOL | float book SIG".into()),
    };
    if amount == 0 {
        return Err("nothing to swap".into());
    }
    // the price may move this much between the quote and the swap (`--slippage BPS`, default 50, at most
    // 1000): Dec 3, an xStock (NVDAx) sale refused at 50 bps three times (Jupiter 6001) with the US market shut
    let slip: u32 = arg(args, "--slippage")
        .map(|x| x.parse::<u32>().map_err(|_| "--slippage BPS"))
        .transpose()?
        .unwrap_or(50)
        .min(1000);
    let q = chain.rpc.get_json(&format!(
        "{JUP}/quote?inputMint={input}&outputMint={output}&amount={amount}&slippageBps={slip}"
    ))?;
    println!(
        "quote: {} {} -> {} {} (impact {}%)",
        q["inAmount"],
        &input.to_string()[..8],
        q["outAmount"],
        &output.to_string()[..8],
        q["priceImpactPct"]
    );
    let body = serde_json::json!({
        "quoteResponse": q,
        "userPublicKey": me.to_string(),
        "wrapAndUnwrapSol": true,
        "dynamicComputeUnitLimit": true,
        "prioritizationFeeLamports": {"priorityLevelWithMaxLamports": {"maxLamports": 2_000_000, "priorityLevel": "high"}}
    });
    let (st, text) = chain.rpc.post_raw(
        &format!("{JUP}/swap"),
        "application/json",
        body.to_string().as_bytes(),
    )?;
    if st != 200 {
        return Err(format!(
            "jupiter swap: HTTP {st}: {}",
            text.chars().take(200).collect::<String>()
        ));
    }
    let v: serde_json::Value = serde_json::from_str(&text).map_err(|e| e.to_string())?;
    let mut tx = base64::Engine::decode(
        &base64::engine::general_purpose::STANDARD,
        v["swapTransaction"].as_str().ok_or("no swapTransaction")?,
    )
    .map_err(|e| e.to_string())?;
    // [n_sigs (compact, 1 here)][sigs][message]: sign the message
    if tx.first() != Some(&1) {
        return Err("expected one signer".into());
    }
    let sig = signer.sign(&tx[65..]);
    tx[1..65].copy_from_slice(&sig);
    let s = chain.send(&tx)?;
    println!("sent {s}");
    for _ in 0..30 {
        std::thread::sleep(Duration::from_secs(2));
        if let Ok(st) = chain.statuses(std::slice::from_ref(&s)) {
            match st.first() {
                Some(Some(Ok(slot))) => {
                    println!(
                        "landed in slot {slot}; {} balance now {}",
                        &mint.to_string()[..8],
                        chain.token_balance(&me, &mint, &prog)?
                    );
                    if airdrop {
                        // not a float: an airdropped coin sold, part of the result
                        match book_extra(&cfg, &chain, &me, &s) {
                            Ok(n) => println!("{n}"),
                            Err(e) => println!("not booked ({e}): run `float book {s}` later"),
                        }
                    }
                    return Ok(());
                }
                Some(Some(Err(e))) => return Err(format!("failed: {e}")),
                _ => {}
            }
        }
    }
    Err("not landed after 60 s (check the signature)".into())
}

fn keygen(args: &[String]) -> Result<(), String> {
    use std::io::Read as _;
    let out = arg(args, "--out").ok_or("keygen --out PATH")?;
    if std::path::Path::new(&out).exists() {
        return Err(format!("{out} exists: not overwritten"));
    }
    let mut seed = zeroize::Zeroizing::new([0u8; 32]);
    std::fs::File::open("/dev/urandom")
        .and_then(|mut f| f.read_exact(&mut seed[..]))
        .map_err(|e| format!("/dev/urandom: {e}"))?;
    let signer = rugsnipe_tx::signer::HotSigner::from_seed(&seed);
    let pubkey = signer.pubkey();
    let mut bytes = zeroize::Zeroizing::new(Vec::with_capacity(64));
    bytes.extend_from_slice(&seed[..]);
    bytes.extend_from_slice(pubkey.as_ref());
    let json = zeroize::Zeroizing::new(format!(
        "[{}]",
        bytes
            .iter()
            .map(|b| b.to_string())
            .collect::<Vec<_>>()
            .join(",")
    ));
    #[cfg(unix)]
    {
        use std::io::Write as _;
        use std::os::unix::fs::OpenOptionsExt;
        let mut f = std::fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o400)
            .open(&out)
            .map_err(|e| format!("{out}: {e}"))?;
        f.write_all(json.as_bytes())
            .map_err(|e| format!("{out}: {e}"))?;
    }
    // the file loads back to the same address
    let back = rugsnipe_tx::signer::HotSigner::load_file(std::path::Path::new(&out))
        .map_err(|e| format!("{out}: {e}"))?;
    if back.pubkey() != pubkey {
        return Err("the written keypair does not load back".into());
    }
    println!("{pubkey}");
    eprintln!(
        "wrote {out} (0400). Fund this address with SOL; keep a copy of the file somewhere safe."
    );
    Ok(())
}

// ---------------------------------------------------------------- copier

fn copy_cfg(args: &[String]) -> Result<rugsnipe_long::copier::CopierCfg, String> {
    let p = arg(args, "--config").unwrap_or("/etc/rugsnipe/copier.toml".into());
    let text = std::fs::read_to_string(&p).map_err(|e| format!("{p}: {e}"))?;
    rugsnipe_long::copier::CopierCfg::from_toml_str(&text)
}

/// The hot config's gRPC feed: its URL and token.
fn grpc_of(
    hot: &rugsnipe_core::config::Config,
    k: &rugsnipe_tx::senders::ApiKeys,
    file: &str,
) -> Result<(String, Option<String>), String> {
    if !hot.feeds.grpc.enabled || hot.feeds.grpc.url.is_empty() {
        return Err(format!("{file}: [feeds] grpc is not enabled"));
    }
    let url = keys::resolve_url(k, &hot.feeds.grpc.url)?;
    let x = if hot.feeds.grpc.x_token.is_empty() {
        None
    } else {
        Some(
            k.get(&hot.feeds.grpc.x_token)
                .ok_or_else(|| format!("feeds.grpc.x_token {:?} not in the api-keys file", hot.feeds.grpc.x_token))?
                .to_string(),
        )
    };
    Ok((url, x))
}

fn copy_run(args: &[String]) -> Result<(), String> {
    use rugsnipe_long::copier::{Copier, Exec, Inbox, LiveExec, PaperExec, Signal};
    let cfg = copy_cfg(args)?;
    let text = std::fs::read_to_string(&cfg.hot_config).map_err(|e| format!("{}: {e}", cfg.hot_config))?;
    let hot = rugsnipe_core::config::Config::from_toml_str(&text).map_err(|e| format!("{}: {e}", cfg.hot_config))?;
    let k = keys::api_keys(&cfg.api_keys)?;
    if cfg.rpc_url.is_empty() {
        return Err("copier.toml: rpc_url is empty (a URL or cred:NAME)".into());
    }
    let rpc_url = keys::resolve_url(&k, &cfg.rpc_url)?;
    let wallets = cfg.wallets();
    // a config of signal targets only needs no feed
    let (url, x_token) = if wallets.is_empty() { (String::new(), None) } else { grpc_of(&hot, &k, &cfg.hot_config)? };
    let mut inboxes: Vec<Inbox> = cfg.targets.iter().filter(|t| !t.signal.is_empty()).map(|t| Inbox::open_at_end(&t.signal)).collect();
    let (exec, me): (Box<dyn Exec>, String) = match cfg.mode {
        Mode::On => {
            let signer = keys::copier_wallet(&cfg.wallet_file)
                .map_err(|e| format!("mode on needs the copier wallet: {e}"))?;
            let me = signer.pubkey().to_string();
            let out = if cfg.senders.is_empty() {
                None
            } else {
                Some(Out::build(&hot, &k, &cfg.senders)?)
            };
            (Box::new(LiveExec::new(Rpc::new(&rpc_url), signer, out, cfg.clone())), me)
        }
        Mode::Log => (Box::new(PaperExec::new(Rpc::new(&rpc_url), cfg.clone())), "paper".into()),
        Mode::Off => return Err("copier.toml: mode off".into()),
    };
    let mut cp = Copier::new(cfg.clone(), exec)?;
    let n = cp.load_state()?;
    let rules: Vec<String> = cfg
        .targets
        .iter()
        .map(|t| {
            format!(
                "{} {} {:?} its buy >= {} SOL, stake {} (frac {} cap {}), tp {} stop {} hold {} s, follow its sale {}, max_open {}",
                t.name, if t.signal.is_empty() { t.wallet.chars().take(8).collect::<String>() } else { format!("signals {}", t.signal) },
                t.coins, t.min_sol, t.stake_sol, t.stake_frac, t.stake_cap_sol,
                t.take_profit, t.stop, t.max_hold_s, t.follow_sell, t.max_open
            )
        })
        .collect();
    println!(
        "copier start: mode {:?} wallet {me} open {n} daily stop {} SOL, max_open {} | {} | senders {:?} + rpc | feed {}",
        cfg.mode,
        cfg.daily_stop_sol,
        cfg.max_open,
        rules.join(" | "),
        cfg.senders,
        if url.is_empty() { "none (signals only)".to_string() } else { keys::redact(&url) }
    );
    let mut read_signals = |cp: &mut Copier<Box<dyn Exec>>| {
        for ib in inboxes.iter_mut() {
            for line in ib.poll() {
                match (Signal::parse(&line), cp.signal_target(&ib.path)) {
                    (Ok(sg), Some(i)) => cp.on_signal(i, &sg),
                    (Err(e), _) => eprintln!("copier: {}: {e}: {line}", ib.path),
                    (_, None) => {}
                }
            }
        }
    };
    if wallets.is_empty() {
        cp.feed_up = true;
        loop {
            read_signals(&mut cp);
            cp.on_tick();
            std::thread::sleep(Duration::from_millis(100));
        }
    }
    let (tx, rx) = std::sync::mpsc::channel();
    let _h = feed::spawn(
        feed::FeedCfg {
            url,
            x_token,
            copied: wallets[0],
            more: wallets[1..].to_vec(),
            ours: None,
            pump: false,
        },
        tx,
    );
    // no buys until the feed says it is up
    cp.feed_up = false;
    let wait = Duration::from_millis(if inboxes_n(&cfg) > 0 { 100 } else { 500 });
    loop {
        read_signals(&mut cp);
        match rx.recv_timeout(wait) {
            Ok(feed::FeedMsg::Tx(feed::Src::Copied, t)) => {
                // the feed's newest slot now, not the queue's: a buy that waited behind a swap is seen as old
                cp.tip_slot = feed::latest_slot();
                cp.on_tx(&t)
            }
            Ok(feed::FeedMsg::Up(u)) => cp.set_feed(u),
            Ok(_) => {}
            Err(std::sync::mpsc::RecvTimeoutError::Timeout) => {}
            Err(std::sync::mpsc::RecvTimeoutError::Disconnected) => {
                return Err("copier: the feed thread ended".into())
            }
        }
        cp.on_tick();
    }
}

fn inboxes_n(cfg: &rugsnipe_long::copier::CopierCfg) -> usize {
    cfg.targets.iter().filter(|t| !t.signal.is_empty()).count()
}

fn copy_status(args: &[String]) -> Result<(), String> {
    use std::collections::BTreeMap;
    let cfg = copy_cfg(args)?;
    let off = tz_offset(args);
    let last: usize = arg(args, "--last").and_then(|x| x.parse().ok()).unwrap_or(15);
    let text = std::fs::read_to_string(&cfg.journal).unwrap_or_default();
    let now = now_ms();
    let day = |ms: u64| ((ms / 1000) as i64 + off).div_euclid(86_400);
    let today = day(now);
    #[derive(Default)]
    struct Agg {
        buys: u32,
        failed: u32,
        closed: u32,
        won: u32,
        net: i64,
        closed_today: u32,
        net_today: i64,
    }
    let mut by: BTreeMap<(String, bool), Agg> = BTreeMap::new();
    let mut sells = vec![];
    for line in text.lines() {
        let Ok(v) = serde_json::from_str::<serde_json::Value>(line) else { continue };
        let key = (v["target"].as_str().unwrap_or("-").to_string(), v["paper"].as_bool().unwrap_or(true));
        let ts = v["ts"].as_u64().unwrap_or(0);
        match v["ev"].as_str() {
            Some("buy") => by.entry(key).or_default().buys += 1,
            Some("buy-failed") => by.entry(key).or_default().failed += 1,
            Some("sell") => {
                let a = by.entry(key).or_default();
                let net = v["net"].as_i64().unwrap_or(0);
                a.closed += 1;
                a.net += net;
                if net > 0 {
                    a.won += 1;
                }
                if day(ts) == today {
                    a.closed_today += 1;
                    a.net_today += net;
                }
                sells.push(v);
            }
            _ => {}
        }
    }
    println!("copier ({:?}), times at UTC{:+}h", cfg.mode, off / 3600);
    println!("  {:<12} {:<5} {:>5} {:>6} {:>7} {:>5} {:>10} {:>7} {:>10}", "wallet", "kind", "buys", "failed", "closed", "won", "net SOL", "today", "today SOL");
    for ((t, paper), a) in &by {
        println!(
            "  {:<12} {:<5} {:>5} {:>6} {:>7} {:>5} {:>+10.4} {:>7} {:>+10.4}",
            t,
            if *paper { "paper" } else { "real" },
            a.buys,
            a.failed,
            a.closed,
            a.won,
            a.net as f64 / 1e9,
            a.closed_today,
            a.net_today as f64 / 1e9
        );
    }
    if let Ok(st) = std::fs::read_to_string(&cfg.state) {
        if let Ok(book) = serde_json::from_str::<Vec<rugsnipe_long::copier::Pos>>(&st) {
            let open: Vec<_> = book.iter().filter(|p| p.open()).collect();
            println!("  open now: {}", open.len());
            for p in open {
                println!(
                    "    #{} {} {} since {} ({} s), cost {:.4} SOL, last value {}{}",
                    p.id,
                    p.target,
                    &p.mint[..8],
                    hhmm(p.opened_ms, off),
                    now.saturating_sub(p.opened_ms) / 1000,
                    p.cost as f64 / 1e9,
                    p.last_value.map(|v| format!("{:.4} SOL", v as f64 / 1e9)).unwrap_or("-".into()),
                    p.exit.as_ref().map(|r| format!(", selling ({r}, {} tries)", p.tries)).unwrap_or_default()
                );
            }
        }
    }
    println!("  last {} closed:", last.min(sells.len()));
    for v in sells.iter().rev().take(last) {
        println!(
            "    {} {} {} {} held {} s, cost {:.4} back {:.4} net {:+.4} SOL ({})",
            hhmm(v["ts"].as_u64().unwrap_or(0), off),
            v["target"].as_str().unwrap_or("-"),
            &v["mint"].as_str().unwrap_or("-")[..8.min(v["mint"].as_str().unwrap_or("-").len())],
            v["reason"].as_str().unwrap_or("-"),
            v["held_s"].as_u64().unwrap_or(0),
            v["cost"].as_u64().unwrap_or(0) as f64 / 1e9,
            v["proceeds"].as_u64().unwrap_or(0) as f64 / 1e9,
            v["net"].as_i64().unwrap_or(0) as f64 / 1e9,
            v["route"].as_str().unwrap_or("-")
        );
    }
    Ok(())
}

fn copy_replay(args: &[String]) -> Result<(), String> {
    use rugsnipe_long::copier::{Copier, PaperExec};
    let mut cfg = copy_cfg(args)?;
    cfg.mode = Mode::Log;
    // a replay is paper at today's prices: it never writes the service's journal or state (its paper positions would
    // be picked up by the running copier); --journal FILE keeps its lines
    cfg.state = String::new();
    cfg.journal = arg(args, "--journal").unwrap_or_default();
    cfg.kill_file = String::new();
    let url = match arg(args, "--rpc") {
        Some(u) if u.starts_with('@') => std::fs::read_to_string(&u[1..])
            .map_err(|e| format!("{}: {e}", &u[1..]))?
            .trim()
            .to_string(),
        Some(u) => u,
        None => cfg.rpc_url.clone(),
    };
    if !url.starts_with("http") {
        return Err("copy-replay: --rpc URL (or @file holding it)".into());
    }
    let tick_s: u64 = arg(args, "--tick-s").and_then(|x| x.parse().ok()).unwrap_or(30);
    // the signatures: every argument that is not a flag or a flag's value
    let mut sigs = vec![];
    let mut i = 0;
    while i < args.len() {
        if args[i].starts_with("--") {
            i += 2;
            continue;
        }
        sigs.push(args[i].clone());
        i += 1;
    }
    let rpc = Rpc::new(&url);
    let mut cp = Copier::new(cfg.clone(), PaperExec::new(Rpc::new(&url), cfg.clone()))?;
    for s in &sigs {
        let v = rpc.transaction(s)?;
        let t = TxLite::from_rpc_json(&v)?;
        println!("replay {} slot {} signer {}", &s[..12.min(s.len())], t.slot, t.signer().map(|p| p.to_string()).unwrap_or_default());
        cp.on_tx(&t);
        cp.on_tick();
    }
    let end = now_ms() + tick_s * 1000;
    while now_ms() < end && cp.open_count(None) > 0 {
        std::thread::sleep(Duration::from_millis(500));
        cp.on_tick();
    }
    println!(
        "replay done: {} open, today's result {:+.4} SOL (paper)",
        cp.open_count(None),
        cp.day_net() as f64 / 1e9
    );
    Ok(())
}

/// The start lines' note on `tp_fast` (it replaces `take_profit` on the copy leg).
fn tp_fast_text(f: &[f64]) -> String {
    match *f {
        [low, within_s, high] => format!(" (not used: tp_fast {low}x, or {high}x when it got to {low}x within {within_s}s of its buy)"),
        _ => String::new(),
    }
}
