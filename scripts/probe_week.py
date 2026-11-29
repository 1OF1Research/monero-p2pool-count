#!/usr/bin/env python3
"""Probe: tip, week boundary heights, observer found_blocks coverage.
One-off helper for the P2Pool count (monero-room)."""
import json, urllib.request, datetime

NODES = {
    "stackwallet": "https://monero.stackwallet.com:18081/json_rpc",
    "cakewallet": "https://xmr-node.cakewallet.com:18081/json_rpc",
}

def rpc(url, method, params=None, timeout=30):
    body = {"jsonrpc": "2.0", "id": "0", "method": method}
    if params is not None:
        body["params"] = params
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["result"]

def header_ts(url, h):
    return rpc(url, "get_block_header_by_height", {"height": h})["block_header"]["timestamp"]

def main():
    url = NODES["stackwallet"]
    tip = rpc(url, "get_last_block_header")["block_header"]
    print("tip:", tip["height"], tip["hash"][:16], "ts", tip["timestamp"],
          datetime.datetime.utcfromtimestamp(tip["timestamp"]).isoformat())
    tip2 = rpc(NODES["cakewallet"], "get_last_block_header")["block_header"]
    print("tip (cake):", tip2["height"], tip2["hash"][:16], "match:", tip2["hash"] == tip["hash"])

    start = int(datetime.datetime(2026, 11, 22, tzinfo=datetime.timezone.utc).timestamp())
    end = int(datetime.datetime(2026, 11, 29, tzinfo=datetime.timezone.utc).timestamp())
    print("week ts:", start, end)

    def first_height_at_or_after(ts, lo, hi):
        # smallest h in (lo, hi] with header_ts(h) >= ts; header_ts(lo) < ts assumed roughly
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if header_ts(url, mid) >= ts:
                hi = mid
            else:
                lo = mid
        return hi

    # rough brackets: 720 blocks/day
    approx_end = tip["height"] - 450          # first block >= Nov 29 00:00 is below tip
    approx_start = approx_end - 5040
    h_end = first_height_at_or_after(end, approx_end - 200, approx_end + 200)
    h_start = first_height_at_or_after(start, approx_start - 200, approx_start + 200)
    print("first height with ts >= week start:", h_start, "ts", header_ts(url, h_start),
          "| prev:", header_ts(url, h_start - 1))
    print("first height with ts >= week end:  ", h_end, "ts", header_ts(url, h_end),
          "| prev:", header_ts(url, h_end - 1))
    print("span heights (by boundary):", h_start, "..", h_end - 1, "count", h_end - h_start)

if __name__ == "__main__":
    main()
