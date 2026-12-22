# EQR-02 §8.1 implemented, and two receipts that qualify that probably should not

`draft-watts-agent-evidence-boundary-02` gives eight verification checks (§8) and a normative
`qualifies_for_policy` procedure (§8.1). Both are executable statements, so this directory executes them
and runs five receipts through.

The implementation is mine, written from the text (16 November 2026, rev 02). It is not the author's code.

## Run

```
python make_fixtures.py     # writes fixtures/
python eqr_check.py         # writes out/eqr_results.json
```

## Five receipts

| receipt | what it is | qualifies |
|---|---|---|
| `01-pass-clean` | all §8.1 conditions met, one evidence descriptor | `true` |
| `02-empty-evidence-pass` | `status=pass`, `requirements_satisfied=true`, **`evidence: []`** | `true` |
| `03-superseded-by-fail` | valid PASS receipt, and a successor exists that `supersedes` it with `status=fail` | `true` |
| `04-negctl-fail-status` | `status=fail` | `false` |
| `05-negctl-indeterminate` | `status=indeterminate` | `false` |

The two negative controls are there so the three `true`s mean something.

## Two observations

**One — the empty-condition rule binds the issuer, not the verifier.** §5.1 says an empty required-condition
set MUST NOT yield PASS, and that a profile requiring no evidence does not need an EQR. But §8.1's
pseudocode checks `status`, `requirements_satisfied`, `blocking_contradictions`, freshness and binding, and
then delegates to local policy. It never looks at the evidence array. So `evidence: []` with
`status=pass` satisfies every line. A verifier whose local profile requires two condition classes cannot
tell from the receipt whether they were evaluated; it can only trust the issuer's own claim, which is the
collapse §11 argues against.

Narrow fix: require the evidence array to be non-empty **and** to carry the class labels the accepted
local profile requires, else `indeterminate`. The verifier already has the profile from step 5, so this
needs no new wire fields.

**Two — supersession is history, not an authorization obligation.** §10 keeps the lifecycle append-only
and forbids treating supersession as deletion. Nothing in §8 or §8.1 tells a verifier to look for a
successor before relying on a PASS receipt, so receipt A remains qualifying after B (which supersedes A
and says `fail`) exists. My run reproduces that. Options: treat "a successor exists and is not the
receipt being evaluated" as `indeterminate`, or require resolution to the head of the supersession chain.
The first is smaller; the second is what an authorization path probably wants.

## What this does not do

- No signature is verified. Step 2 is marked *not established* rather than treated as passing — the only
  honest option here, since a receipt that cannot be authenticated is INVALID by the draft's own §11 table.
- The local profile and trust policy are injected as booleans, because they are genuinely local and not
  portable across verifiers.
- The receipts are constructed, not captured.
