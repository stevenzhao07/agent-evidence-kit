# AAGV-02, implemented and then asked to hold its own anti-vacuity claim

`draft-watts-agentic-authority-graph-validation-02` claims, in §5, that a validator must not let a
vacuous universal statement become a positive security result, and it gives a seven-step deterministic
algorithm in §6. A claim like that can be checked by machine, so this directory implements §6 literally
and runs four graphs through it.

The implementation is mine, written from the draft text (16 November 2026, rev 02). It is not the
author's code, and a disagreement here is a disagreement with a reading of the text, not with the
author's intent.

## Four graphs, one command

```
python aagv_check.py            # runs fixtures/*.json, writes out/aagv_results.json
python make_fixtures.py         # regenerates the four graphs
```

| fixture | what it is | verdict |
|---|---|---|
| `01-closed-by-revocation` | one normal path, its second edge revoked, cut set contains that edge | `VALID_CLOSED` |
| `02-vacuous-closed-all-disabled` | same shape, but both business edges were **already disabled** before any cut; the cut set is declared on exactly those edges | `VALID_CLOSED` |
| `03-unknown-inside-cut` | one edge of the normal path has unknown state and is also the cut member | step 6 gives `INDETERMINATE` on G, `VALID_CLOSED` on G−K |
| `04-negctl-sink-without-normal-path` | a second sink with no declared normal path | `INVALID`, step 3 |

`04` exists so the other three mean something: the implementation does reject what §5 says to reject.

## Two things the run shows

**One — the anti-vacuity rules govern empty declarations, not empty state.** §5 rejects an empty root
set, an empty sink set, an empty normal-path inventory, an uncovered sink, and a graph with no
structural root-to-sink path. Graph `02` satisfies all five, and its structural cut is dominating, so
step 5 passes and step 7 returns `VALID_CLOSED`. Yet nothing in that graph was ever enabled: the
`CLOSED` verdict is what you get from a snapshot where the operation was never possible, and it is the
same three-letter answer as `01`, where a revocation was actually exercised. A reader cannot tell the
two apart from the outcome.

A narrow fix would be to require at least one declared normal path to be enabled in the snapshot, or to
return a distinct outcome (for example `CLOSED_NEVER_OPENED`) when every edge on every normal path is
disabled. The second option keeps the information instead of throwing it away, which is the same reason
the draft already prefers `INDETERMINATE` to assuming closure.

**Two — step 6 does not say which graph it is evaluated on.** §3 defines a *relevant unknown edge* by
reachability from a root and structural reachability to a sink, but step 6 does not say whether that is
computed on G or after removing each cut set. On `03` the two readings give different verdicts:
`INDETERMINATE` if evaluated on G, `VALID_CLOSED` if evaluated on G−K. Two conforming implementations
can therefore disagree on the same object, which is the one thing a deterministic algorithm is for.

## What this does not show

- It does not show the draft is wrong; both items are about what the text does and does not specify.
- It does not establish anything about any deployment. The graphs are constructed, not captured.
- It is not a third-party run of anyone's code: there is no code in the draft to run.
