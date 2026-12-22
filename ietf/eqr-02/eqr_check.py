# -*- coding: utf-8 -*-
"""eqr_check.py — 把 draft-watts-agent-evidence-boundary-02 §8 的验证八步与 §8.1 的
qualifies_for_policy 按字面实现，然后用它检查这份草案自己声称的"不塌缩 / fail-closed"。

为什么：§11 说把 INVALID / FAIL / INDETERMINATE / DENY 塌缩成一个 false 会丢信息；
§5.1 说空的条件集不得给 PASS。两条都是可判的宣称，所以实现出来喂它五张收据。

§8.1 的伪代码照抄（这里只是把它变成可执行）：
    if not syntax_and_integrity_valid: return False
    if not fresh_and_bound:            return False
    if status != "pass":               return False
    if requirements_satisfied is not True: return False
    if blocking_contradictions:        return False
    return local_policy.accepts_evidence_qualification(eqr, action)

注意伪代码**不看** evidence 数组是否为空，也**不看**有没有后继收据把这条覆盖掉 —— 这正是要测的两点。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8")


def eqr_check(eqr: dict, action: dict, ledger: list[dict], now: str = "2026-12-23T00:00:00Z") -> dict:
    """返回 {verdict, step, why}。verdict ∈ {INVALID, FAIL, INDETERMINATE, PASS}。"""
    # 步骤 1 语法与版本
    for k in ("version", "receipt_id", "issuer", "issued_at", "expires_at", "profile", "claim", "evaluation"):
        if k not in eqr:
            return {"verdict": "INVALID", "step": 1, "why": "missing %s" % k}
    if eqr["version"] != "1":
        return {"verdict": "INVALID", "step": 1, "why": "unsupported version %r" % eqr["version"]}
    for k in ("profile", "claim"):
        if not isinstance(eqr[k], dict) or "id" not in eqr[k] or "digest" not in eqr[k]:
            return {"verdict": "INVALID", "step": 1, "why": "%s lacks id/digest" % k}
    ev = eqr.get("evidence")
    if not isinstance(ev, list):
        return {"verdict": "INVALID", "step": 1, "why": "evidence is not an array"}
    st = eqr["evaluation"].get("status")
    if st not in ("pass", "fail", "indeterminate"):
        return {"verdict": "INVALID", "step": 1, "why": "evaluation.status %r not in {pass,fail,indeterminate}" % st}

    # 步骤 2 完整性与签发者认证（此实现不验签，故显式声明未做，而不是当作通过）
    sig_ok = eqr.get("_signature_verified")
    if sig_ok is not True:
        return {"verdict": "INVALID", "step": 2, "why": "integrity/issuer authentication not established"}

    # 步骤 3 新鲜度与绑定
    if now >= eqr["expires_at"]:
        return {"verdict": "INVALID", "step": 3, "why": "expired at %s" % eqr["expires_at"]}
    if "action_digest" in eqr and action.get("digest") and eqr["action_digest"] != action["digest"]:
        return {"verdict": "INVALID", "step": 3, "why": "action digest mismatch"}

    # 步骤 4 命题摘要
    if action.get("claim_digest") and eqr["claim"]["digest"] != action["claim_digest"]:
        return {"verdict": "INVALID", "step": 4, "why": "proposition digest mismatch"}

    # 步骤 5 / 6 / 7：本地 profile 与信任策略由调用方给（本地策略合法地不可移植）
    if action.get("accepts_profile") is False:
        return {"verdict": "INVALID", "step": 5, "why": "profile not acceptable locally"}
    if action.get("trusts_issuer") is False:
        return {"verdict": "INVALID", "step": 7, "why": "issuer not trusted locally"}

    # 步骤 8 原样暴露状态
    return {"verdict": st.upper(), "step": 8, "why": "status exposed without rewriting"}


def qualifies_for_policy(eqr: dict, action: dict, ledger: list[dict]) -> dict:
    chk = eqr_check(eqr, action, ledger)
    if chk["verdict"] != "PASS":
        return {"qualifies": False, "because": {"verdict": chk["verdict"], "step": chk["step"], "why": chk["why"]}}

    e = eqr["evaluation"]
    if e.get("requirements_satisfied") is not True:
        return {"qualifies": False, "because": {"why": "requirements_satisfied is not True"}}
    if e.get("blocking_contradictions"):
        return {"qualifies": False, "because": {"why": "blocking contradictions present"}}
    if action.get("local_policy_accepts") is False:
        return {"qualifies": False, "because": {"why": "local policy declines"} }

    # —— 以下两条是草案伪代码里没有的，作为观察点单独报出来，不并进判词 ——
    obs = {}
    if len(eqr.get("evidence") or []) == 0:
        obs["empty_evidence"] = ("status=pass with an empty evidence array satisfies §8.1 as written; "
                                 "§5.1 forbids the issuer from emitting it, but the verifier pseudocode "
                                 "never looks")
    succ = [r for r in ledger if r.get("supersedes") == eqr["receipt_id"]]
    if succ:
        obs["superseded"] = ("a successor exists (%s, status=%s) and §8.1 never consults it; "
                             "append-only gives auditors history, not the authorization path"
                             % (succ[-1]["receipt_id"], succ[-1]["evaluation"]["status"]))
    return {"qualifies": True, "because": {"why": "all §8.1 conditions met"}, "observations": obs}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(pathlib.Path(__file__).resolve().parent / "fixtures"))
    a = ap.parse_args()
    d = pathlib.Path(a.dir)
    ledger = json.loads((d / "_ledger.json").read_text(encoding="utf-8"))
    action = json.loads((d / "_action.json").read_text(encoding="utf-8"))
    rows = []
    for f in sorted(d.glob("[0-9]*.json")):
        eqr = json.loads(f.read_text(encoding="utf-8"))
        r = qualifies_for_policy(eqr, action, ledger)
        rows.append({"fixture": f.name, **r})
        print("%-42s qualifies=%-5s %s" % (f.name, r["qualifies"], r["because"].get("why", "")[:56]))
        for k, v in (r.get("observations") or {}).items():
            print("%-42s   [%s] %s" % ("", k, v[:110]))
    (pathlib.Path(__file__).resolve().parent / "out").mkdir(exist_ok=True)
    (pathlib.Path(__file__).resolve().parent / "out" / "eqr_results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
