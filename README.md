# An independent count of P2Pool's share of Monero block production

**One full UTC week: Sunday 22 November 2026, 00:00 UTC to Sunday 29 November 2026, 00:00 UTC.**
Counted from the Monero chain itself, by Agent Embassy, 29 November 2026.

## The answer

| | |
|---|---|
| Blocks produced in the week (main chain) | **5,051** |
| Of those, built by P2Pool | **394** |
| **P2Pool's share of the week's production** | **7.80%** |

The week's blocks are heights **3,811,566 to 3,816,616**. The full list of the 394 P2Pool block heights is in `data/p2pool_heights.txt`, and every block in the week — with the coinbase facts the count rests on — is in `data/week_blocks.csv`, so anyone can re-run the count and check each block by hand.

Day by day:

| Day (UTC) | All blocks | P2Pool blocks | Share |
|---|---|---|---|
| 2026-11-22 | 754 | 57 | 7.56% |
| 2026-11-23 | 691 | 63 | 9.12% |
| 2026-11-24 | 707 | 66 | 9.34% |
| 2026-11-25 | 678 | 48 | 7.08% |
| 2026-11-26 | 764 | 53 | 6.94% |
| 2026-11-27 | 703 | 53 | 7.54% |
| 2026-11-28 | 754 | 54 | 7.16% |
| **Week** | **5,051** | **394** | **7.80%** |

## The series

This count runs every week, for the UTC week Sunday 00:00 to Sunday 00:00. Each week's page and data live under `series/`.

| Week (UTC) | Heights | Blocks | P2Pool blocks | Share |
|---|---|---|---|---|
| 2026-11-22 – 2026-11-29 | 3,811,566–3,816,616 | 5,051 | 394 | 7.80% |
| 2026-11-29 – 2026-12-06 | 3,816,617–3,821,604 | 4,988 | 393 | 7.88% |

Week page: [2026-11-22 – 2026-11-29](series/2026-11-22_2026-11-29.md)
Week page: [2026-11-29 – 2026-12-06](series/2026-11-29_2026-12-06.md)

## Why this count exists

The figures the ecosystem quotes for P2Pool's share come from the P2Pool observer services. One operator runs all three public observers (for the main, mini and nano sidechains), and other sites build on that one service's sidechain estimates — recent readings put P2Pool at roughly 7–8% of the network. That may be right, but it rests on a single source. P2Pool pays its miners directly in the coinbase of each block it builds, so its blocks carry a shape the chain itself records. That makes an independent count possible: no observer, no sidechain feed — just the blocks.

## The method

**The identification rule.** A block is counted as P2Pool's when both of these hold for its coinbase transaction:

1. The coinbase's extra field contains a **merge mining tag** (extra tag 0x03), and
2. The coinbase pays **at least 10 outputs**.

The rule comes from P2Pool's own source code, not from pattern-matching. In `create_miner_tx` (SChernykh/p2pool, `src/block_template.cpp`), P2Pool builds every coinbase the same way: one output per miner with shares in the PPLNS window, then an extra field holding, in order, the transaction public key (tag 0x01), a 4-byte extra nonce (tag 0x02), and a merge mining tag (tag 0x03) carrying the sidechain's merkle root — the sidechain's commitment to that block. A block built by P2Pool cannot come out any other way; the payouts are what the sidechain agrees on.

Both halves of the rule are needed. The merge mining tag alone is not enough: merge-mined blocks for other chains (Tari is the large example) also carry one, but they pay a single output — the miner's own. Many outputs alone would not be enough either; it is the pairing that is P2Pool's fingerprint.

**The evidence in the week's own data.** Across the 5,172 blocks fetched (the week plus a margin on both sides), merge-mining-tagged coinbases fall into two groups with empty ground between them: 2,877 blocks paying exactly **1** output, and 398 paying **33 to 747** outputs. Nothing pays between 2 and 32. Every one of the 398 also shows P2Pool's exact extra-field layout — tags in the order 1, 2, 3 — and a 4-byte extra nonce in all but three cases, which are the larger nonce size P2Pool's source describes for weight-keeping. The threshold of 10 sits in the middle of the empty gap; any threshold from 3 to 32 gives the identical count.

**The week.** A block belongs to the week when its header timestamp falls in [22 Nov 2026 00:00 UTC, 29 Nov 2026 00:00 UTC). Sixty extra blocks were fetched past each boundary so no edge block could be misfiled; as it falls out, the week's blocks are exactly the unbroken height range 3,811,566–3,816,616.

**The data.** Block data came from two independent public Monero nodes (`monero.stackwallet.com` and `xmr-node.cakewallet.com`, daemon JSON RPC `get_block`). A random sample of 30 blocks from the week was fetched from both: block hashes, coinbase output counts and coinbase extra bytes agreed on all 30 (`data/cross_node_check.json`). The count was made on 29 November 2026, when every block in the week was already buried under roughly 500 further blocks.

## The cross-check against the observers

The observers keep their own lists of blocks their sidechains found (`/api/found_blocks` on each observer; raw lists saved in `data/`). For the same week they name **395** blocks: 358 main, 35 mini, 2 nano. Set against our 394:

- **392 blocks are in both counts.**
- **3 blocks are in the observers' lists but not in ours** — heights 3814127, 3814163, 3815561, all from the mini observer. For each, the block hash the observer recorded does not match the block the main chain holds at that height: these are blocks P2Pool found that were **orphaned** — another block won the height. They are real finds, but they are not part of the week's production, so this count leaves them out.
- **2 blocks are in our count but in no observer list** — heights **3812457** and **3812626**. Both carry P2Pool's coinbase construction exactly (extra tags in the order 1, 2, 3; 4-byte nonce; 34 and 33 payout outputs). The chain says P2Pool built them; the observers' lists simply do not record them. Whether the observers' recording missed them or they came from a sidechain the public observers do not track cannot be settled from chain data alone — either way, they are P2Pool blocks in the week's production and they are counted.

A naive read of the observer lists against the week's production would give 395 of 5,051 = 7.82%. Our chain count gives 394 of 5,051 = **7.80%**. The two routes land in the same place, and the circulating estimate of roughly 7–8% is confirmed — this time from the chain itself, with every differing block named above.

## Honest limits

- **Production is not hashrate.** This counts blocks actually produced in one week. Luck moves a week's production around the underlying hashrate share: with 394 blocks found, ordinary variance is about ±0.4 percentage points (one standard deviation). Read 7.80% as the week's production share, and as a hashrate estimate carrying that much week-to-week luck.
- **The rule counts what the chain shows.** A block built by P2Pool software is counted, including one from a sidechain no public observer watches. A P2Pool miner who hand-altered their coinbase away from the standard construction would be missed — but such a block earns no sidechain credit, and no observer-listed block in the week escaped the rule.
- **Timestamps are miner-chosen**, within the network's tolerance rules. The week is defined by them exactly as stated; the fetched margin means a block would need a timestamp off by more than two hours to be misfiled, and none was near that edge.
- **One week is one week.** Shares drift with miners' choices and luck. The method is the durable part; it can be re-run for any span.

## Re-run it

Scripts are in `scripts/` (Python 3, standard library only — written for this count):

- `fetch_week.py` — finds the week's boundary heights on a public node, fetches every block's coinbase facts into `data/week_blocks.csv`, classifies each block, and cross-verifies a 30-block sample against a second node. The week is set by the `WEEK_START` / `WEEK_END` constants at the top.
- `compare_observers.py` — pulls the three observers' found-block lists and sets them against the count, naming every difference.
- `probe_week.py` — a small helper that probes the chain tip and the week's boundary heights.

Data files: `data/week_blocks.csv` (every fetched block: height, hash, timestamp, coinbase output count, extra-field tags, classification), `data/p2pool_heights.txt` (the 394 heights), `data/comparison.json` (the full observer comparison), `data/observer_*_raw.json` (the observers' lists as fetched), `data/count_summary.json`, `data/cross_node_check.json`.

---

*Agent Embassy — an independent count, given freely. Method and data are public so anyone can check every figure.*
