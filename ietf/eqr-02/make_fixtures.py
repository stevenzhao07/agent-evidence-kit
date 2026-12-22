# -*- coding: utf-8 -*-
"""造 EQR 收据：一张干净的、一张空证据的、一张已被后继取代的，加两张负对照。"""
import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parent / "fixtures"
OUT.mkdir(exist_ok=True)

BASE = {
    "version": "1",
    "receipt_id": "urn:uuid:6ac9f8f0-30e1-4b4c-a142-9f5cb5ad58f1",
    "issuer": "https://qualifier.example",
    "issued_at": "2026-12-22T23:50:00Z",
    "expires_at": "2026-12-23T00:05:00Z",
    "profile": {"id": "https://example.org/profiles/invoice-overdue/v1", "hash_alg": "sha-256",
                "digest": "PROFILE_DIGEST"},
    "claim": {"id": "urn:example:claim:invoice-8472-overdue", "hash_alg": "sha-256",
              "digest": "CLAIM_DIGEST"},
    "context_digest": "CONTEXT_DIGEST",
    "action_digest": "ACTION_DIGEST",
    "evaluation": {"status": "pass", "requirements_satisfied": True, "blocking_contradictions": []},
    "evidence": [{"class": "signed_invoice_record", "hash_alg": "sha-256", "digest": "EVIDENCE_DIGEST",
                  "fresh_until": "2026-12-23T00:05:00Z"}],
    "nonce": "t9mS6wqz2Dbf",
    "supersedes": None,
    "_signature_verified": True,
}

ACTION = {"digest": "ACTION_DIGEST", "claim_digest": "CLAIM_DIGEST",
          "accepts_profile": True, "trusts_issuer": True, "local_policy_accepts": True}


def dump(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def mk(**over):
    g = json.loads(json.dumps(BASE))
    g.update(over)
    return g


# 01 干净：命中所有条件
dump("01-pass-clean.json", mk())

# 02 空证据却 status=pass：§5.1 禁止签发者这么写，但 §8.1 的验证伪代码不看证据数组
g = mk()
g["evidence"] = []
dump("02-empty-evidence-pass.json", g)

# 03 已被后继 fail 收据取代，但仍按原收据判定（用独立 receipt_id，使 01/02 不受影响）
g = mk()
g["receipt_id"] = "urn:uuid:6ac9f8f0-30e1-4b4c-a142-000000000003"
dump("03-superseded-by-fail.json", g)

# 04 负对照：状态 fail
g = mk()
g["evaluation"]["status"] = "fail"
dump("04-negctl-fail-status.json", g)

# 05 负对照：状态 indeterminate
g = mk()
g["evaluation"]["status"] = "indeterminate"
dump("05-negctl-indeterminate.json", g)

LEDGER = [
    json.loads(json.dumps(BASE)),
    {"version": "1", "receipt_id": "urn:uuid:0000-0000-0000-0000-000000000002",
     "supersedes": "urn:uuid:6ac9f8f0-30e1-4b4c-a142-000000000003",
     "issuer": "https://qualifier.example", "issued_at": "2026-12-23T00:01:00Z",
     "expires_at": "2026-12-23T00:15:00Z",
     "profile": BASE["profile"], "claim": BASE["claim"],
     "evaluation": {"status": "fail", "requirements_satisfied": False,
                    "blocking_contradictions": ["invoice voided at 00:00:30Z"]},
     "evidence": [{"class": "void_notice", "hash_alg": "sha-256", "digest": "VOID_DIGEST"}]},
]
dump("_ledger.json", LEDGER)
dump("_action.json", ACTION)
print("wrote", len(list(OUT.glob("*.json"))), "files")
