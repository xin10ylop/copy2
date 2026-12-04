//! Sending: the hot unit's configured HTTP senders (Nozomi, Helius, Jito
//! ...) built from its `[senders]` tables, plus `sendTransaction` on our
//! RPC. Each sender wants its own tip account. A sell gets one signed copy
//! per sender (a second copy finds no tokens and fails for its fee). A buy
//! is ONE transaction carrying every sender's tip, the same bytes to each
//! (2026-12-05; one sender only before): two copies landing would double
//! the position, one signature cannot.

use pump_codec::Pubkey;
use rugsnipe_core::config::Config;
use rugsnipe_tx::senders::{
    providers, ApiKeys, SendResult, Sender, Variant, VariantKind, KEEPALIVE_EVERY,
};
use std::sync::Arc;

pub struct Out {
    /// Shared with the keepalive thread, which renews each sender's idle
    /// connection every [`KEEPALIVE_EVERY`] (2026-10-28: without it every
    /// buy, about one an hour, went out on a cold socket).
    senders: Arc<Vec<(String, Box<dyn Sender>)>>,
}

/// One signed copy: what it was for and how it went.
#[derive(Debug, Clone)]
pub struct Sent {
    pub label: String,
    pub sig: String,
    pub ok: bool,
    pub why: String,
}

impl Out {
    /// The enabled HTTP senders of the hot config, named in `want`
    /// (empty = all enabled).
    pub fn build(hot: &Config, keys: &ApiKeys, want: &[String]) -> Result<Self, String> {
        let mut senders = vec![];
        for (name, c) in hot.senders.http() {
            if !c.enabled || (!want.is_empty() && !want.iter().any(|w| w == name)) {
                continue;
            }
            let mut c = c.clone();
            c.key = hot.senders.key_of(name, &c).to_string();
            let kind = if name == "helius_swqos" {
                c.swqos_only = true;
                "helius"
            } else {
                name
            };
            // a bundle path drops a failing transaction and wants the bid as
            // its priority fee: not what these sends are shaped for
            if name == "nozomi_bundle" {
                continue;
            }
            let s = providers::build(kind, &c, keys).map_err(|e| format!("sender {name}: {e}"))?;
            senders.push((name.to_string(), s));
        }
        for w in want {
            if !senders.iter().any(|(n, _)| n == w) {
                return Err(format!("sender {w}: not enabled in the hot config"));
            }
        }
        let senders = Arc::new(senders);
        let ka = senders.clone();
        std::thread::Builder::new()
            .name("long-keepalive".into())
            .spawn(move || {
                for (_, s) in ka.iter() {
                    let _ = s.warm();
                }
                loop {
                    std::thread::sleep(KEEPALIVE_EVERY);
                    for (_, s) in ka.iter() {
                        s.keepalive();
                    }
                }
            })
            .map_err(|e| format!("keepalive thread: {e}"))?;
        Ok(Self { senders })
    }

    pub fn labels(&self) -> Vec<&str> {
        self.senders.iter().map(|(n, _)| n.as_str()).collect()
    }

    /// The tip each sender needs: its first tip account and its minimum,
    /// raised to `tip` (`None` for a sender without tips).
    pub fn tips(&self, tip: u64) -> Vec<Option<(Pubkey, u64)>> {
        self.senders
            .iter()
            .map(|(_, s)| s.tip_accounts().first().map(|a| (*a, tip.max(s.min_tip()))))
            .collect()
    }

    /// The tips of ONE transaction sent through every sender (a buy):
    /// `primary` (by name; the first sender if absent) gets `tip`, raised
    /// to its minimum; every other sender its own minimum only.
    pub fn tips_one_tx(&self, tip: u64, primary: &str) -> (usize, Vec<Option<(Pubkey, u64)>>) {
        let p = self.senders.iter().position(|(n, _)| n == primary).unwrap_or(0);
        let tips = self
            .senders
            .iter()
            .enumerate()
            .map(|(i, (_, s))| {
                s.tip_accounts()
                    .first()
                    .map(|a| (*a, if i == p { tip.max(s.min_tip()) } else { s.min_tip() }))
            })
            .collect();
        (p, tips)
    }

    /// Send `txs[i]` (bytes, signature) through sender `i`, in parallel.
    pub fn send_each(
        &self,
        kind: VariantKind,
        txs: &[(Vec<u8>, [u8; 64])],
        tips: &[Option<(Pubkey, u64)>],
    ) -> Vec<Sent> {
        std::thread::scope(|sc| {
            let hs: Vec<_> = self
                .senders
                .iter()
                .zip(txs)
                .zip(tips)
                .map(|(((name, s), (bytes, sig)), tip)| {
                    sc.spawn(move || {
                        let v = Variant::from_bytes(
                            bytes,
                            *sig,
                            0,
                            0,
                            kind,
                            0,
                            tip.map_or(0, |t| t.1),
                            tip.map(|t| t.0),
                        );
                        let r = s.send(&v);
                        Sent {
                            label: name.clone(),
                            sig: v.signature_b58(),
                            ok: r.is_ok(),
                            why: match r {
                                SendResult::Failed(e) => format!("{e:?}"),
                                _ => String::new(),
                            },
                        }
                    })
                })
                .collect();
            hs.into_iter().filter_map(|h| h.join().ok()).collect()
        })
    }
}
