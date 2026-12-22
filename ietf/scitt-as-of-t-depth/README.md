# Depth of the block 979731 anchor, read from two sources

For `ietf-wg-scitt/examples#9` (point-in-time verification), on Jonna1976's point that draft 3 states no
confirmation depth, and on the number CryptoGeekPT read from his own node.

## What was read

Two independent public HTTP APIs, same minute, block height 979731, 2026-12-22T23:52Z:

| source | tip height | depth | block hash | header time (UTC) |
|---|---|---|---|---|
| mempool.space | 981244 | 1514 | `000000000000000000016369adcafa064c0dc61f234896d5f0c4edf88a3f17f7` | 2026-12-11T23:08:17Z |
| blockstream.info | 981244 | 1514 | same | same |

Both return merkle root `bb8c0ccad363623306b3ae3ea38e04104238bc3b7b18d3fb18cff18dc064e1ab`, which is the
root the OpenTimestamps proof reaches. CryptoGeekPT's 1486 confirmations at tip 981216 is the same
arithmetic about three hours earlier: 981216 − 979731 + 1 = 1486. His header time and ours are identical.

Script: `depth_spread.py`; output: `out/depth_spread.json`. Nothing here touches the verdicts; the four
answers in draft 3 do not change.

## What the number is not

It is a provider's assertion about the tip, read by height. Two providers agreeing is **not** a validated
header chain. They can agree and both be behind — harmless, because an under-counted depth only delays the
answer — or both be following a chain the verifier never checked, which is not harmless: an over-counted
depth admits an anchor a reorg can remove. The error is asymmetric, and the asymmetry is the reason the
basis has to be recorded, not the number.

The thread already reports a basis for bounds (signed claim / independent / service's own) and, after
giskard09, for tolerances (read from the chain / consensus rule / stated convention). Depth is a third
number of the same kind:

- validated by the verifier's own header chain up to a checkpoint it trusts;
- read from a source, with the source named — an assertion;
- a policy constant (six, in draft-fassbender-scitt-time-anchor §4.1) — a convention, not a guarantee.

## Where it sits

Depth is a precondition of the anchor step, not a weakening of the bound. Below the required depth the
anchored checkpoint is removed from the evidence set, and the case falls back to whatever evidence remains —
`PRESENT_ONLY_AFTER_T` if a later authenticated inclusion exists, `NOT_ESTABLISHED` otherwise. It is not a
fourth presence verdict, and it is never evidence of absence.

Keep the reading separate from the finding: depth is a function of the moment it is read, the bound is not.
The record should carry `{depth measured, tip height, read time, required depth, basis of the requirement}`
next to the presence verdict; recomputing tomorrow changes only that block.

## Limits

No full node was used. Both sources are HTTP APIs; the header is what they served, not a header chain this
verifier walked. That is exactly the "assertion" row above, and it is why the point is about basis rather
than about 1514 being right.
