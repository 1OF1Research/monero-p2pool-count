#!/usr/bin/env python3
"""Cross-check the chain-derived P2Pool count against the three public
P2Pool observers' own found-block lists, over the same UTC week.

One-off script for the monero-room P2Pool gift (2026-11-29).
Observer APIs: https://{,mini.,nano.}p2pool.observer/api/found_blocks
The observers track their sidechains directly; their lists are the
independent record our chain-derived rule is proven against.
"""
import csv, datetime, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
WEEK_START = int(datetime.datetime(2026, 11, 22, tzinfo=datetime.timezone.utc).timestamp())
WEEK_END = int(datetime.datetime(2026, 11, 29, tzinfo=datetime.timezone.utc).timestamp())
OBSERVERS = {
    "main": "https://p2pool.observer/api/found_blocks?limit=1000",
    "mini": "https://mini.p2pool.observer/api/found_blocks?limit=1000",
    "nano": "https://nano.p2pool.observer/api/found_blocks?limit=1000",
}

def fetch(url, path):
    subprocess.run(["curl", "-s", "--max-time", "60", url, "-o", path], check=True)
    with open(path) as f:
        return json.load(f)

def main():
    obs = {}
    for name, url in OBSERVERS.items():
        raw = fetch(url, os.path.join(DATA, f"observer_{name}_raw.json"))
        in_week = [b for b in raw if WEEK_START <= b["main_block"]["timestamp"] < WEEK_END]
        obs[name] = sorted(b["main_block"]["height"] for b in in_week)
        print(f"observer {name}: {len(raw)} fetched, {len(in_week)} in week")
    obs_all = sorted(set().union(*[set(v) for v in obs.values()]))
    overlap = (set(obs["main"]) & set(obs["mini"])) | (set(obs["main"]) & set(obs["nano"])) | (set(obs["mini"]) & set(obs["nano"]))
    print("observer union:", len(obs_all), " cross-chain duplicate heights:", sorted(overlap))

    rows = {}
    with open(os.path.join(DATA, "week_blocks.csv")) as f:
        for r in csv.DictReader(f):
            rows[int(r["height"])] = r
    week = [r for r in rows.values() if int(r["in_week"]) == 1]
    ours = sorted(int(r["height"]) for r in week if int(r["is_p2pool"]) == 1)
    total = len(week)
    print(f"ours: {len(ours)} of {total} week blocks = {100.0*len(ours)/total:.3f}%")
    print(f"observer union share: {100.0*len(obs_all)/total:.3f}%")

    ours_set, obs_set = set(ours), set(obs_all)
    only_ours = sorted(ours_set - obs_set)
    only_obs = sorted(obs_set - ours_set)
    print("in our count but NOT in any observer list:", only_ours)
    print("in observer lists but NOT in our count:", only_obs)
    for h in only_ours + only_obs:
        r = rows.get(h)
        if r:
            print(f"  height {h}: outputs={r['coinbase_outputs']} tags={r['extra_tags']} "
                  f"nonce_size={r['extra_nonce_size']} mm_depth={r['mm_depth']} ts={r['timestamp']}")

    result = {
        "week_start_ts": WEEK_START, "week_end_ts": WEEK_END,
        "total_blocks_in_week": total,
        "our_p2pool_count": len(ours), "our_share_pct": round(100.0 * len(ours) / total, 3),
        "observer_counts": {k: len(v) for k, v in obs.items()},
        "observer_union_count": len(obs_all),
        "observer_union_share_pct": round(100.0 * len(obs_all) / total, 3),
        "only_in_our_count": only_ours,
        "only_in_observer_lists": only_obs,
        "our_p2pool_heights": ours,
        "observer_heights": {k: v for k, v in obs.items()},
    }
    with open(os.path.join(DATA, "comparison.json"), "w") as f:
        json.dump(result, f, indent=1)
    with open(os.path.join(DATA, "p2pool_heights.txt"), "w") as f:
        f.write("\n".join(str(h) for h in ours) + "\n")
    print("saved data/comparison.json and data/p2pool_heights.txt")

if __name__ == "__main__":
    main()
