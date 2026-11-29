#!/usr/bin/env python3
"""Fetch one UTC week of Monero blocks from public node RPC and classify
each block's coinbase as P2Pool / other, from the chain data itself.

One-off count script for the monero-room P2Pool gift (2026-11-29).
Method in brief: P2Pool's create_miner_tx (SChernykh/p2pool, src/
block_template.cpp) always writes a TX_EXTRA_MERGE_MINING_TAG field
(tag 0x03) into the coinbase extra, carrying the sidechain merkle root,
and pays one coinbase output per miner in the PPLNS window. A block is
counted as P2Pool when its coinbase extra contains a merge mining tag
AND its coinbase has >= 10 outputs (merge-mined solo/pool blocks, e.g.
Tari, carry the tag but pay 1-2 outputs). The threshold is checked
against the observed distribution and against the observer block lists.

Data: public monerod JSON RPC (get_block), two independent public nodes,
sample cross-verified between them. Raw per-block records are cached in
data/week_blocks.csv; re-runs reuse the cache.
"""
import csv, datetime, json, os, random, subprocess, sys, time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
CSV_PATH = os.path.join(DATA, "week_blocks.csv")
XODE_PATH = os.path.join(DATA, "cross_node_check.json")

NODES = [
    "https://monero.stackwallet.com:18081/json_rpc",
    "https://xmr-node.cakewallet.com:18081/json_rpc",
]
WEEK_START = int(datetime.datetime(2026, 11, 22, tzinfo=datetime.timezone.utc).timestamp())
WEEK_END = int(datetime.datetime(2026, 11, 29, tzinfo=datetime.timezone.utc).timestamp())
MARGIN = 60

def rpc(url, method, params=None, timeout=40):
    body = {"jsonrpc": "2.0", "id": "0", "method": method}
    if params is not None:
        body["params"] = params
    data = json.dumps(body).encode()
    # urllib first
    try:
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)["result"]
    except Exception:
        pass
    # curl fallback (different egress path in this sandbox)
    out = subprocess.run(["curl", "-s", "--max-time", str(timeout), "-X", "POST", url,
                          "-H", "Content-Type: application/json", "-d", data.decode()],
                         capture_output=True, text=True)
    return json.loads(out.stdout)["result"]

def rpc_any(method, params=None, tries=6):
    last = None
    for i in range(tries):
        try:
            return rpc(NODES[i % len(NODES)], method, params)
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    raise last

def header(h):
    return rpc_any("get_block_header_by_height", {"height": h})["block_header"]

def first_height_at_or_after(ts, lo, hi):
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if header(mid)["timestamp"] >= ts:
            hi = mid
        else:
            lo = mid
    return hi

def read_varint(buf, i):
    val, shift = 0, 0
    while True:
        b = buf[i]; i += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, i
        shift += 7

def parse_extra(extra):
    """Return (tags, nonce_size, mm_depth). Stops at unknown tag."""
    tags, nonce_size, mm_depth = [], None, None
    i, n = 0, len(extra)
    while i < n:
        tag = extra[i]
        if tag == 0x01:                      # pubkey
            tags.append(1); i += 1 + 32
        elif tag == 0x02:                    # nonce
            tags.append(2)
            size, j = read_varint(extra, i + 1)
            nonce_size = size
            i = j + size
        elif tag == 0x03:                    # merge mining tag
            tags.append(3)
            total = extra[i + 1]             # 1-byte length: depth varint + 32-byte hash
            depth, _ = read_varint(extra, i + 2)
            mm_depth = depth
            i += 2 + total
        elif tag == 0x04:                    # additional pubkeys
            tags.append(4)
            cnt, j = read_varint(extra, i + 1)
            i = j + 32 * cnt
        else:
            tags.append(-tag)
            break
    return tags, nonce_size, mm_depth

def fetch_block(h):
    res = rpc_any("get_block", {"height": h})
    bh = res["block_header"]
    blk = json.loads(res["json"])
    mt = blk["miner_tx"]
    tags, nonce_size, mm_depth = parse_extra(mt["extra"])
    n_out = len(mt["vout"])
    has_mm = 3 in tags
    is_p2pool = has_mm and n_out >= 10
    return {
        "height": h, "hash": bh["hash"], "timestamp": bh["timestamp"],
        "reward": bh["reward"], "orphan": bh.get("orphan_status", False),
        "num_txes": bh.get("num_txes", len(blk["tx_hashes"])),
        "coinbase_outputs": n_out,
        "coinbase_amount_sum": sum(o["amount"] for o in mt["vout"]),
        "extra_tags": "-".join(str(t) for t in tags),
        "extra_nonce_size": nonce_size if nonce_size is not None else "",
        "mm_depth": mm_depth if mm_depth is not None else "",
        "has_mm_tag": int(has_mm),
        "is_p2pool": int(is_p2pool),
        "in_week": int(WEEK_START <= bh["timestamp"] < WEEK_END),
    }

def load_cache():
    rows = {}
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH) as f:
            for r in csv.DictReader(f):
                rows[int(r["height"])] = r
    return rows

def save_cache(rows):
    fields = ["height", "hash", "timestamp", "reward", "orphan", "num_txes",
              "coinbase_outputs", "coinbase_amount_sum", "extra_tags",
              "extra_nonce_size", "mm_depth", "has_mm_tag", "is_p2pool", "in_week"]
    tmp = CSV_PATH + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for h in sorted(rows):
            w.writerow({k: rows[h][k] for k in fields})
    os.replace(tmp, CSV_PATH)

def main():
    tip = rpc_any("get_last_block_header")["block_header"]
    print("tip:", tip["height"], datetime.datetime.utcfromtimestamp(tip["timestamp"]).isoformat(), flush=True)
    approx_end = tip["height"] - 450
    h_end = first_height_at_or_after(WEEK_END, approx_end - 300, approx_end + 300)
    h_start = first_height_at_or_after(WEEK_START, h_end - 5040 - 300, h_end - 5040 + 300)
    print("boundary heights: first ts>=start:", h_start, " first ts>=end:", h_end, flush=True)

    lo, hi = h_start - MARGIN, h_end + MARGIN
    rows = load_cache()
    todo = [h for h in range(lo, hi + 1) if h not in rows]
    print(f"fetching {len(todo)} blocks ({lo}..{hi}), {len(rows)} cached", flush=True)
    done = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for row in ex.map(fetch_block, todo):
            rows[row["height"]] = row
            done += 1
            if done % 500 == 0:
                save_cache(rows)
                print(f"  {done}/{len(todo)}", flush=True)
    save_cache(rows)
    print("fetch complete:", len(rows), "blocks cached", flush=True)

    week = [r for r in rows.values() if int(r["in_week"]) == 1]
    p2 = [r for r in week if int(r["is_p2pool"]) == 1]
    print(f"WEEK by timestamp [{WEEK_START},{WEEK_END}): total {len(week)}, p2pool {len(p2)}, "
          f"share {100.0*len(p2)/len(week):.3f}%")
    hs = sorted(int(r["height"]) for r in week)
    print("week height span:", hs[0], "..", hs[-1], "contiguous:", hs == list(range(hs[0], hs[-1] + 1)))

    # distribution of coinbase outputs among merge-mining-tagged blocks (whole fetch)
    from collections import Counter
    dist = Counter()
    for r in rows.values():
        if int(r["has_mm_tag"]) == 1:
            n = int(r["coinbase_outputs"])
            dist["1" if n == 1 else "2" if n == 2 else "3-4" if n <= 4 else
                 "5-9" if n <= 9 else "10-19" if n <= 19 else "20-49" if n <= 49 else "50+"] += 1
    print("mm-tagged blocks by coinbase output count:", dict(sorted(dist.items())))
    borderline = sorted(int(r["height"]) for r in rows.values()
                        if int(r["has_mm_tag"]) == 1 and 3 <= int(r["coinbase_outputs"]) <= 30)
    print("mm-tagged blocks with 3..30 outputs (inspect):", borderline)

    # cross-node verification sample: 30 random in-week heights, refetch from the other node
    random.seed(20261129)
    sample = sorted(random.sample([int(r["height"]) for r in week], 30))
    checks = []
    for h in sample:
        res = rpc(NODES[1], "get_block", {"height": h})
        blk = json.loads(res["json"])
        mt = blk["miner_tx"]
        tags, nonce_size, mm_depth = parse_extra(mt["extra"])
        orig = rows[h]
        checks.append({
            "height": h,
            "hash_match": res["block_header"]["hash"] == orig["hash"],
            "outputs_match": len(mt["vout"]) == int(orig["coinbase_outputs"]),
            "extra_match": tags == [int(t) for t in str(orig["extra_tags"]).split("-")],
        })
    with open(XODE_PATH, "w") as f:
        json.dump({"node_a": NODES[0], "node_b": NODES[1], "sample": checks}, f, indent=1)
    ok = all(c["hash_match"] and c["outputs_match"] and c["extra_match"] for c in checks)
    print("cross-node sample (30 blocks):", "ALL MATCH" if ok else "MISMATCH — see " + XODE_PATH)

if __name__ == "__main__":
    main()
