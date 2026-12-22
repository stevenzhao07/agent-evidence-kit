#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_h1_csv.py — 把 themes#13 里口头约定的 join 规则做成能跑的判据。

规则只有一条，其余都是它的推论：

  只有当两条记录说的是同一个 (subject, version, decision_ref) 时，
  才允许计算偏移；否则结果是版本分歧，偏移为 null，不是"偏移很大"。

为什么单独写这个：Nelson 在 2026-12-21 要一份 illustrative CSV（V1 到达、接收方仍读 V0，
两个时刻都要，且带 decision reference）。口头回答过，但文件没交；交文件时如果只给表不给判据，
读的人无法知道这张表到底能不能被误读成"延迟 4 ticks"。所以表 + 判据一起给。

三档判词（只有三档，没有第四档）：JOINED / SPLIT_VERSION / NOT_EVALUABLE。
  JOINED         同一 (subject, version, decision_ref) 有两侧记录，给出 ticks 差
  SPLIT_VERSION  决策时读到的版本与源侧版本不同 —— 偏移不存在
  NOT_EVALUABLE  缺列、缺行、或同一 (subject, version, decision_ref) 只有一侧 —— 不猜

用法：
  python check_h1_csv.py                                  # 跑本目录的 CSV
  python check_h1_csv.py --negctl                         # 把决策行改成 V1，判据必须变成 JOINED
  python check_h1_csv.py --csv <path> --json <out.json>
退出码：0 JOINED；1 SPLIT_VERSION；2 NOT_EVALUABLE；3 判据自身出错（不算通过）
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
REQUIRED = ("tick", "event", "observer", "side", "subject", "version", "digest_ref", "decision_ref")
SOURCES = ("source", "link_arrival")
RECEIVER_DECISION = "relying_party"


def load(path: pathlib.Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return rows


def judge(rows: list[dict]) -> dict:
    missing = [c for c in REQUIRED if not rows or c not in rows[0]]
    if missing:
        return {"verdict": "NOT_EVALUABLE", "reason": "missing columns: %s" % ", ".join(missing)}

    for i, r in enumerate(rows, 2):
        blank = [c for c in REQUIRED if not (r.get(c) or "").strip()]
        if blank:
            return {"verdict": "NOT_EVALUABLE", "reason": "row %d blank field(s): %s" % (i, ", ".join(blank))}

    try:
        src_versions = {(r["subject"], r["decision_ref"], r["version"])
                        for r in rows if r["side"] in SOURCES}
        dec = [r for r in rows if r["side"] == RECEIVER_DECISION and "read at decision" in r["event"].lower()]
        if not dec:
            return {"verdict": "NOT_EVALUABLE", "reason": "no receiver read-at-decision row"}
        d = dec[0]
        key = (d["subject"], d["decision_ref"], d["version"])

        if key not in src_versions:
            return {
                "verdict": "SPLIT_VERSION",
                "offset_from_issue": None,
                "offset_from_arrival": None,
                "subject": d["subject"],
                "decision_ref": d["decision_ref"],
                "source_versions": sorted(v for (_, _, v) in src_versions),
                "receiver_read_version": d["version"],
                "why": "decision read a version the source side never issued; an offset between these two records would be invented",
            }

        arrival = [r for r in rows if r["side"] == "link_arrival" and
                   (r["subject"], r["decision_ref"], r["version"]) == key]
        issue = [r for r in rows if r["side"] == "source" and
                 (r["subject"], r["decision_ref"], r["version"]) == key]
        if not arrival:
            return {"verdict": "NOT_EVALUABLE", "reason": "same version on both sides but no arrival row to measure from"}
        # 一个偏移数字必须带基线，否则同一批 tick 能读出两个都"对"的数（本轮首跑就撞上：
        # 从签发出发是 4，从到达算起是 2，只说"偏移 4"等于没说基线）。
        return {"verdict": "JOINED",
                "offset_from_issue": (int(d["tick"]) - int(issue[0]["tick"])) if issue else None,
                "offset_from_arrival": int(d["tick"]) - int(arrival[0]["tick"]),
                "baseline_declared": False,
                "baseline_note": "record must name its baseline; without it the same ticks read as two different offsets",
                "subject": d["subject"], "version": d["version"], "decision_ref": d["decision_ref"],
                "issue_tick": int(issue[0]["tick"]) if issue else None,
                "arrival_tick": int(arrival[0]["tick"]), "read_tick": int(d["tick"])}
    except Exception as e:
        return {"verdict": "NOT_EVALUABLE", "reason": "judge error: %s: %s" % (type(e).__name__, e)}


def negctl(rows: list[dict]) -> list[dict]:
    """把决策行与后续行改成源侧版本 V1 —— 同样的数字，应当变成 JOINED 偏移 4。"""
    out = []
    for r in rows:
        r = dict(r)
        if r["side"] == RECEIVER_DECISION:
            r["version"] = "V1"
            r["digest_ref"] = "sha256:a1c0ffee0000000000000000000000000000000000000000000000000000a1"
        out.append(r)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(HERE / "h1_v1_arrives_v0_read.csv"))
    ap.add_argument("--json", default="")
    ap.add_argument("--negctl", action="store_true")
    a = ap.parse_args()

    rows = load(pathlib.Path(a.csv))
    if a.negctl:
        rows = negctl(rows)
    res = judge(rows)
    print(json.dumps(res, ensure_ascii=False, indent=1))

    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    if a.negctl:
        ok = (res.get("verdict") == "JOINED" and res.get("offset_from_issue") == 4 and res.get("offset_from_arrival") == 2)
        print("\\nNEGCTL OK: 同一批数字改成同版本后，判据给出 JOINED（签发基线 4 / 到达基线 2，两者都报）" if ok
              else "\nNEGCTL FAIL: 判据没有按预期翻面")
        return 0 if ok else 3

    return {"JOINED": 0, "SPLIT_VERSION": 1}.get(res.get("verdict"), 2)


if __name__ == "__main__":
    sys.exit(main())

