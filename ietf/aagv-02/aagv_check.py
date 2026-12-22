# -*- coding: utf-8 -*-
"""aagv_check.py — 把 draft-watts-agentic-authority-graph-validation-02 §6 的七步算法
按字面实现，然后用它检查这份草案自己声称的"不让空泛真理变成正面安全结果"是否成立。

为什么写这个：草案 §5 说 AAGV 不允许"空集上的全称命题"被提升为正面安全结论，§6 给了确定性算法。
宣称能被机器判，就应该被机器判一次 —— 这里把算法实现出来，喂它四个图，看它在哪个图上给出
VALID_CLOSED 而这个 CLOSED 其实是靠"所有边都被标成 disabled"换来的。

算法照抄 §6（步骤号对应草案原文）：
  1 schema + 重复标识符
  2 引用完整性
  3 每条 normal path 的连续性/根/汇，且覆盖每个 sink
  4 根→汇结构可达，若不可达 INVALID
  5 每个 cut set：成员边必须声明可撤销；移除后重算，仍有 sink 可达则 INVALID
  6 存在与根→汇路线相关的 unknown 边则 INDETERMINATE
  7 只用 enabled 边重算：有 sink 可达 VALID_OPEN，否则 VALID_CLOSED

步骤 6 在 G 上算还是 G−K 上算，草案没写。两种读法都给，标 ambiguous。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8")

REQ = ("version", "graph_id", "snapshot_seq", "captured_at", "authority_epoch",
       "roots", "sinks", "nodes", "edges", "normal_paths", "cut_sets")


def load(p: pathlib.Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def step1(g: dict) -> str | None:
    for k in REQ:
        if k not in g:
            return "missing field %s" % k
    ids = [n["id"] for n in g["nodes"]] + [e["id"] for e in g["edges"]]
    if len(ids) != len(set(ids)):
        return "duplicate identifier"
    return None


def step2(g: dict) -> str | None:
    node_ids = {n["id"] for n in g["nodes"]}
    edge_ids = {e["id"] for e in g["edges"]}
    for r in g["roots"]:
        if r not in node_ids:
            return "root %s not declared" % r
    for s in g["sinks"]:
        if s not in node_ids:
            return "sink %s not declared" % s
    for e in g["edges"]:
        if e["from"] not in node_ids or e["to"] not in node_ids:
            return "edge %s endpoint not declared" % e["id"]
    for np in g["normal_paths"]:
        for x in np["edges"]:
            if x not in edge_ids:
                return "normal path %s uses undeclared edge %s" % (np["id"], x)
    for k in g["cut_sets"]:
        for x in k["edges"]:
            if x not in edge_ids:
                return "cut set %s uses undeclared edge %s" % (k["id"], x)
    return None


def step3(g: dict) -> str | None:
    by_id = {e["id"]: e for e in g["edges"]}
    covered = set()
    for np in g["normal_paths"]:
        chain = [by_id[x] for x in np["edges"]]
        if not chain:
            return "normal path %s is empty" % np["id"]
        if chain[0]["from"] not in g["roots"]:
            return "normal path %s does not start at a declared root" % np["id"]
        if chain[-1]["to"] not in g["sinks"]:
            return "normal path %s does not end at a declared sink" % np["id"]
        for a, b in zip(chain, chain[1:]):
            if a["to"] != b["from"]:
                return "normal path %s is not contiguous at %s" % (np["id"], a["id"])
        covered.add(chain[-1]["to"])
    for s in g["sinks"]:
        if s not in covered:
            return "sink %s has no declared normal path (§5 anti-vacuity)" % s
    return None


def reach(g: dict, *, states: set[str], drop: set[str] = frozenset()) -> set[str]:
    adj: dict[str, list[str]] = {}
    for e in g["edges"]:
        if e["id"] in drop or e["state"] not in states:
            continue
        adj.setdefault(e["from"], []).append(e["to"])
    seen, stack = set(g["roots"]), list(g["roots"])
    while stack:
        n = stack.pop()
        for m in adj.get(n, []):
            if m not in seen:
                seen.add(m)
                stack.append(m)
    return seen


def validate(g: dict) -> dict:
    for i, f in enumerate((step1, step2, step3), 1):
        msg = f(g)
        if msg:
            return {"verdict": "INVALID", "failed_step": i, "why": msg}

    if not (reach(g, states={"enabled", "disabled", "unknown"}) & set(g["sinks"])):
        return {"verdict": "INVALID", "failed_step": 4, "why": "no structural root-to-sink path"}

    for k in g["cut_sets"]:
        members = {e["id"]: e for e in g["edges"] if e["id"] in k["edges"]}
        for eid, e in members.items():
            if not e.get("enforcement", {}).get("revocable"):
                return {"verdict": "INVALID", "failed_step": 5, "why": "cut edge %s is not revocable" % eid}
        if reach(g, states={"enabled", "disabled", "unknown"}, drop=set(members)) & set(g["sinks"]):
            return {"verdict": "INVALID", "failed_step": 5, "why": "cut set %s is non-dominating" % k["id"]}

    # 步骤 6：判"相关 unknown 边"。§3 的定义是：unknown 状态、且其源从某个 root 结构可达、
    # 且其目标在结构上能到达某个 sink。草案没规定在 G 上判还是在移除各 cut set 之后判（G-K），
    # 两种读法都给出来 —— 因为同一张图在两种读法下一个是 INDETERMINATE、一个是 VALID_CLOSED。
    adj: dict[str, list[str]] = {}
    radj: dict[str, list[str]] = {}
    for e in g["edges"]:
        adj.setdefault(e["from"], []).append(e["to"])
        radj.setdefault(e["to"], []).append(e["from"])
    sinks = set(g["sinks"])

    def walk(nodes, graph):
        seen, stack = set(nodes), list(nodes)
        while stack:
            n = stack.pop()
            for m in graph.get(n, []):
                if m not in seen:
                    seen.add(m)
                    stack.append(m)
        return seen

    from_root = walk(g["roots"], adj)
    to_sink = walk(sinks, radj)
    relevant = {e["id"] for e in g["edges"]
                if e["state"] == "unknown" and e["from"] in from_root and e["to"] in to_sink}
    cut_all = {x for k in g["cut_sets"] for x in k["edges"]}
    reading_g = bool(relevant)
    reading_g_minus_k = bool(relevant - cut_all)

    if reading_g_minus_k:
        return {"verdict": "INDETERMINATE", "failed_step": 6,
                "why": "a relevant unknown-state edge remains outside every cut set",
                "unknown_relevant": sorted(relevant)}
    if reading_g:
        verdict6 = "INDETERMINATE"
        why6 = ("every relevant unknown edge sits inside a cut set: reading step 6 on G gives "
                "INDETERMINATE, reading it on G-K gives VALID_CLOSED; the draft does not say which")
    else:
        verdict6, why6 = None, None

    if reach(g, states={"enabled"}) & set(g["sinks"]):
        v7 = "VALID_OPEN"
    else:
        v7 = "VALID_CLOSED"
    out = {"verdict": v7, "failed_step": None if not verdict6 else 6, "why": why6 or "enabled-edge reachability decides"}
    if verdict6:
        out["ambiguous_step6"] = {"on_G": verdict6, "on_G_minus_K": v7}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("graphs", nargs="*")
    ap.add_argument("--dir", default=str(pathlib.Path(__file__).resolve().parent / "fixtures"))
    a = ap.parse_args()
    files = [pathlib.Path(x) for x in a.graphs] or sorted(pathlib.Path(a.dir).glob("*.json"))
    rows = []
    for f in files:
        r = validate(load(f))
        rows.append({"fixture": f.name, **r})
        print("%-40s %-14s step=%-4s %s" % (f.name, r["verdict"], r["failed_step"], r["why"][:66]))
        if "ambiguous_step6" in r:
            print("%-40s   step6 两种读法：%s" % ("", r["ambiguous_step6"]))
    pathlib.Path(__file__).resolve().parent.joinpath("out").mkdir(exist_ok=True)
    pathlib.Path(__file__).resolve().parent.joinpath("out", "aagv_results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
