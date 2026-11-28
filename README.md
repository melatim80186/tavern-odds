# Tavern Odds

Binary prediction markets on Gno.land (Onyx testnet), priced by a logarithmic market scoring rule (LMSR). Gnome Tavern hackathon entry.

- **Live realm:** https://onyx.testnets.gno.land/r/g1lm95v9pqlxtxwc9k8m0rw87agjx5nk3d7waz6l/tavernodds
- **Realm code + docs:** [`tavernodds/`](tavernodds/) — `market.gno` (lifecycle), `lmsr.gno` (fixed-point pricing), `render.gno`, tests, `gnomod.toml`
- **Vendored deps:** [`vendor/`](vendor/) — local copies of the `gno.land/p/nt/*` packages the realm imports, so `gno test` works offline

Anyone creates a YES/NO market (question + close time + liquidity `b` + resolver) by seeding at least `ceil(b*ln(2))` ugnot. Traders buy/sell YES/NO shares (GRC20 tokens, two per market) at LMSR prices; the resolver settles after close; after a 24h dispute window, winning shares redeem 1 ugnot each.

Market #1 traded live on 2026-11-28: "Will BTC close above $60,000 on 2026-11-29?" — seed 700,000 ugnot, 100 YES bought @ 51 ugnot, 40 sold → 20 ugnot refund, resolved **YES**.

## Test

```bash
export PATH="$HOME/.gno/bin:$PATH" GNOROOT="$HOME/.gno/src"
gno test ./...   # 15 tests: 8 pricing + 7 lifecycle, all PASS
```

See [`tavernodds/README.md`](tavernodds/README.md) for design notes and on-chain usage.
