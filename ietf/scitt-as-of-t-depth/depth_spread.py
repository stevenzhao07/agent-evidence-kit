# -*- coding: utf-8 -*-
"""depth_spread.py — 从一个块高读出"确认数"这个数在各来源上的分布，并标明每个数的依据。

问题（SCITT examples#9, Jonna1976 2026-12-22）：note 没写确认深度，落在被重组掉的块上的锚不给任何界。
本脚本不改任何判定，只回答一件事：同一个块 979731，在若干公开 HTTP 接口上读到的 tip 与深度各是多少，
以及这些数分别是什么性质（自己验证过的头链 / 某个服务商对链尖的断言）。
"""
import json
import datetime
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0"}
HEIGHT = 979731


def text(u, t=30):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read().decode().strip()


def js(u, t=30):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read().decode())


SOURCES = [
    ("mempool.space", "https://mempool.space/api/blocks/tip/height", "https://mempool.space/api/block/%s"),
    ("blockstream.info", "https://blockstream.info/api/blocks/tip/height", "https://blockstream.info/api/block/%s"),
]

out = {"height": HEIGHT, "platform": sys.version.split()[0], "rows": []}
for name, tip_url, blk_url in SOURCES:
    row = {"source": name, "basis": "provider assertion about tip; header fetched by height"}
    try:
        row["read_at_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        row["tip_height"] = int(text(tip_url))
        row["depth"] = row["tip_height"] - HEIGHT + 1
        h = js("https://api.blockcypher.com/v1/btc/main/blocks/%d" % HEIGHT) if False else None
        hdr = js(blk_url.replace("/block/", "/block/") % HEIGHT) if False else None
        bh = text(tip_url.replace("/blocks/tip/height", "/block-height/%d" % HEIGHT))
        row["block_hash"] = bh
        hdr = js(blk_url % bh)
        row["header"] = {k: hdr.get(k) for k in ("height", "timestamp", "version", "merkle_root", "nonce", "bits")}
    except Exception as e:  # noqa: BLE001 — 任何失败都如实记，不猜
        row["error"] = repr(e)[:300]
    out["rows"].append(row)

print(json.dumps(out, ensure_ascii=False, indent=1))
