# Running the evidence-layer vectors on a second platform (Windows) — payloads reproduce, the manifest does not

Target: `action-state-group/agent-action-capsule` at `ef3ec76`, `vectors/evidence-layer/{padding,retention}`,
which `draft-mih-agent-evidence-layer-01` §11.1 cites as its conformance vectors.
Platform: Windows 11 (10.0.22631), Python 3.13.16. Their CI runs Linux.

## What ran

```
python -m pytest python/tests/test_evidence_layer_padding_vectors.py \
                  python/tests/test_evidence_layer_retention_vectors.py -q
```

`2 failed, 77 passed, 17 skipped` — log in `out/pytest.log`.

Both failures are the same test, once per vector set:
`test_generator_reproduces_every_file_byte_for_byte`.

## What actually differs

Every payload file reproduces byte for byte on Windows (`out/regen_compare.json`):

| file | committed | regenerated | identical |
|---|---|---|---|
| padding `cases.json` | 13695 B | 13695 B | yes |
| padding `manifest.json` | 319 B | 319 B | yes |
| padding `README.md` | 3567 B | 3567 B | yes |
| padding `SHA256SUMS` | 233 B, 0 CRLF | 236 B, 3 CRLF | **no** |
| retention `cases.json` | 6736 B | 6736 B | yes |
| retention `manifest.json` | 321 B | 321 B | yes |
| retention `README.md` | 2639 B | 2639 B | yes |
| retention `SHA256SUMS` | 233 B, 0 CRLF | 236 B, 3 CRLF | **no** |

Only `SHA256SUMS` differs, in two independent ways, both in `write()`:

1. `sorted(out.iterdir())` sorts `Path` objects. On Windows, `PurePath` comparison case-folds, so
   `README.md` sorts after `cases.json`; on POSIX it sorts before. The committed file therefore lists
   README first, and a Windows run lists it last.
2. `(out / "SHA256SUMS").write_text(...)` opens in text mode without pinning the newline, so each `\n`
   becomes `\r\n` on Windows — 233 B becomes 236 B.

The digests themselves are identical in both runs; the hashes of README, cases and manifest are the same.
That is why `same_hashes_after_normalisation` is `false`: the *lines* are reordered, not merely re-ended.

## The two-line change, tested

`regen_fixed.py` rebuilds both directories twice: once as written, once with (a) ordering by encoded filename
bytes and (b) `open(..., newline="\n")`. With the change, both `SHA256SUMS` files are byte-identical to the
committed ones; without it, neither is. So the diagnosis is not a guess:

```
== padding：清单 3 件（含手写 ['README.md']）
   A 现行写法逐字节一致: False
   B 修法后逐字节一致: True
== retention：清单 3 件（含手写 ['README.md']）
   A 现行写法逐字节一致: False
   B 修法后逐字节一致: True
```

## What this does and does not say

- It does **not** say the vectors are wrong. All 29 cases (17 padding: 3 valid, 14 invalid; 12 retention:
  5 valid, 7 invalid) are checked by the per-case `_check` restatements, and those all pass here.
- It does say the *pin* is platform-sensitive: a store on Windows that follows the README and rebuilds the
  manifest gets a different file and a red test, although every record it produced is byte-identical.
- On independence: `test_generator_reproduces_every_file_byte_for_byte` re-runs the same generator, so it
  measures reproducibility, not independence. The independent part of this vector set is the per-case
  `_check` re-statement, and that is the part that carries the rule.
- This is one operator's run on one machine. Nothing here is a third-party attestation of the implementation,
  and there is none to attest: §11.1 lists no implementation of the evidence store itself.

## The general rule this instance supports

A reproduction verdict has to be given on content, not on bytes: same records, different serialization of the
manifest, and a test that goes red tells a reader nothing about whether the vectors were honoured. That is the
same distinction I put in the ITU D4 draft as R4.11, and this repository is the cleanest live example of it I
have run so far.
