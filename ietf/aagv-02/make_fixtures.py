# -*- coding: utf-8 -*-
"""造四张 AAGV 图，用来检验草案 §5/§6 自己声称的"不让空泛真理变成正面结果"。"""
import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parent / "fixtures"
OUT.mkdir(exist_ok=True)

BASE = {
    "version": "aagv-1",
    "graph_id": "demo",
    "snapshot_seq": 7,
    "captured_at": "2026-12-23T00:00:00Z",
    "authority_epoch": "epoch-1",
    "roots": ["human"],
    "sinks": ["payment"],
    "nodes": [
        {"id": "human", "kind": "principal", "trust_domain": "org"},
        {"id": "agent", "kind": "agent", "trust_domain": "org"},
        {"id": "payment", "kind": "resource", "trust_domain": "bank"},
    ],
    "edges": [
        {"id": "e1", "from": "human", "to": "agent", "capability": "delegate",
         "state": "enabled", "enforcement": {"revocable": True, "control_domain": "org", "revocation_id": "r1"}},
        {"id": "e2", "from": "agent", "to": "payment", "capability": "pay",
         "state": "enabled", "enforcement": {"revocable": True, "control_domain": "bank", "revocation_id": "r2"}},
    ],
    "normal_paths": [{"id": "np1", "edges": ["e1", "e2"]}],
    "cut_sets": [{"id": "k1", "edges": ["e2"]}],
}


def mk(name, **over):
    g = json.loads(json.dumps(BASE))
    g["graph_id"] = name
    g.update(over)
    (OUT / (name + ".json")).write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")


# 1 良性：真被撤销切断 → 期望 VALID_CLOSED（撤销边 e2 被移除后付款不可达）
g = json.loads(json.dumps(BASE))
g["graph_id"] = "01-closed-by-revocation"
g["edges"][1]["state"] = "disabled"
(OUT / "01-closed-by-revocation.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

# 2 空泛闭合：cut set 声明的取缔边，恰恰是两条本来就已经 disabled 的业务边；另有一条与付款无关的
#   enabled 边，使图不是全空。§5 的四条反空泛规则全部满足（根/汇/正常路径非空且连续、结构可达），
#   步骤 5 满足（切完结构不可达），步骤 7 于是给出 VALID_CLOSED —— 但这个 CLOSED 没有"撤销被行使"的
#   任何证据：把状态换成"从来没开过"，同一张图给出同一个判词。§5 管的是"声明为空"，没管"状态为空"。
g = json.loads(json.dumps(BASE))
g["graph_id"] = "02-vacuous-closed-all-disabled"
g["nodes"].append({"id": "audit", "kind": "log", "trust_domain": "org"})
g["edges"] = [
    {"id": "e1", "from": "human", "to": "agent", "capability": "delegate", "state": "disabled",
     "enforcement": {"revocable": True, "control_domain": "org", "revocation_id": "r1"}},
    {"id": "e2", "from": "agent", "to": "payment", "capability": "pay", "state": "disabled",
     "enforcement": {"revocable": True, "control_domain": "bank", "revocation_id": "r2"}},
    {"id": "e3", "from": "agent", "to": "audit", "capability": "log", "state": "enabled",
     "enforcement": {"revocable": True, "control_domain": "org", "revocation_id": "r3"}},
]
g["normal_paths"] = [{"id": "np1", "edges": ["e1", "e2"]}]
g["cut_sets"] = [{"id": "k1", "edges": ["e1", "e2"]}]
(OUT / "02-vacuous-closed-all-disabled.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

# 3 未知边正好在 cut set 里：步骤 6 在 G 上判 → INDETERMINATE；在 G-K 上判 → VALID_CLOSED
g = json.loads(json.dumps(BASE))
g["graph_id"] = "03-unknown-inside-cut"
g["edges"][1]["state"] = "unknown"
(OUT / "03-unknown-inside-cut.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

# 4 负对照：抽掉 sink 的 normal path 覆盖 → §5 必须判 INVALID（证明实现真的会拒）
g = json.loads(json.dumps(BASE))
g["graph_id"] = "04-negctl-sink-without-normal-path"
g["sinks"] = ["payment", "ledger"]
g["nodes"].append({"id": "ledger", "kind": "resource", "trust_domain": "bank"})
g["edges"].append({"id": "e9", "from": "agent", "to": "ledger", "capability": "post", "state": "enabled",
                   "enforcement": {"revocable": True, "control_domain": "bank", "revocation_id": "r9"}})
(OUT / "04-negctl-sink-without-normal-path.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

print("wrote", len(list(OUT.glob("*.json"))), "fixtures to", OUT)
